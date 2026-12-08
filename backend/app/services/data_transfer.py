"""Export all data of an instance into one ZIP file and import it on another (moving servers).

The file holds every table as JSON lines plus a manifest. It does not depend on the database:
an export from SQLite can be imported into PostgreSQL. Secrets (switch passwords, SSH keys,
configuration backups) are stored encrypted with the instance's ``CESMA_SECRET_KEY``; in the
file they are encrypted with a passphrase chosen at export instead, and the import encrypts
them again with the key of the new instance. Without the passphrase the file is useless.
"""

import base64
import hashlib
import json
import os
import secrets
import tempfile
import zipfile
from collections.abc import Iterator
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from alembic.runtime.migration import MigrationContext
from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import DateTime, Table, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from app.core.crypto import SecretBox
from app.core.db import Base, ensure_utc, utcnow
from app.core.errors import NotFoundError, ValidationFailedError
from app.models import Job, JobStatus

FORMAT = "cesma-export"
FORMAT_VERSION = 1
MANIFEST = "manifest.json"
MIN_PASSPHRASE = 8
#: login sessions belong to the old server; they are dropped on import
SKIPPED = frozenset({"user_sessions"})
#: traffic counters: millions of rows, rebuilt by polling within days (optional in the export)
STATISTICS = frozenset({"port_counter_samples"})
#: columns encrypted with the instance key: in the file encrypted with the passphrase
ENCRYPTED: dict[str, tuple[str, ...]] = {
    "credential_profiles": ("secrets_encrypted",),
    "devices": ("api_password_encrypted",),
    "backups": ("config_encrypted",),
}
BATCH = 1000
KDF_ROUNDS = 390_000
CHECK = b"cesma-export"
UPLOAD_DIR = Path(tempfile.gettempdir()) / "cesma-import"


def _fernet(passphrase: str, salt: bytes) -> Fernet:
    key = hashlib.pbkdf2_hmac("sha256", passphrase.encode(), salt, KDF_ROUNDS)
    return Fernet(base64.urlsafe_b64encode(key))


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    raise TypeError(f"Cannot export {type(value).__name__}")


def tables(include_statistics: bool = True) -> list[Table]:
    """All exported tables, parents before children (the order of the import)."""
    return [
        t
        for t in Base.metadata.sorted_tables
        if t.name not in SKIPPED and (include_statistics or t.name not in STATISTICS)
    ]


async def schema_revision(conn: AsyncConnection) -> str | None:
    """The Alembic revision of the database (None for a schema made without migrations)."""
    return await conn.run_sync(lambda sync: MigrationContext.configure(sync).get_current_revision())


# --- Export ----------------------------------------------------------------------------------


async def export_data(
    db: AsyncSession,
    box: SecretBox,
    target: Path,
    *,
    passphrase: str,
    include_statistics: bool,
    created_by: str,
    app_version: str,
) -> dict[str, Any]:
    """Write the ZIP file to ``target``; returns its manifest."""
    if len(passphrase) < MIN_PASSPHRASE:
        raise ValidationFailedError(f"The passphrase needs at least {MIN_PASSPHRASE} characters")
    salt = os.urandom(16)
    fernet = _fernet(passphrase, salt)
    counts: dict[str, int] = {}
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for table in tables(include_statistics):
            secret_columns = ENCRYPTED.get(table.name, ())
            count = 0
            with archive.open(f"data/{table.name}.jsonl", "w", force_zip64=True) as out:
                rows = await db.stream(select(table).order_by(*table.primary_key.columns))
                async for row in rows.mappings():
                    record = dict(row)
                    for column in secret_columns:
                        if record.get(column):
                            try:
                                plain = box.decrypt(record[column])
                            except ValueError as exc:
                                raise ValidationFailedError(
                                    f"{table.name} #{record.get('id')}: {exc}"
                                ) from exc
                            record[column] = fernet.encrypt(plain.encode()).decode()
                    line = json.dumps(record, default=_json_default, ensure_ascii=False)
                    out.write(line.encode() + b"\n")
                    count += 1
            counts[table.name] = count
        manifest = {
            "format": FORMAT,
            "format_version": FORMAT_VERSION,
            "app_version": app_version,
            "schema_revision": await schema_revision(await db.connection()),
            "created_at": utcnow().isoformat(),
            "created_by": created_by,
            "statistics": include_statistics,
            "salt": base64.b64encode(salt).decode(),
            "check": fernet.encrypt(CHECK).decode(),
            "tables": counts,
        }
        archive.writestr(MANIFEST, json.dumps(manifest, indent=2))
    return manifest


# --- Import ----------------------------------------------------------------------------------


def read_manifest(path: Path) -> dict[str, Any]:
    try:
        with zipfile.ZipFile(path) as archive:
            manifest: dict[str, Any] = json.loads(archive.read(MANIFEST))
    except (zipfile.BadZipFile, KeyError, ValueError) as exc:
        raise ValidationFailedError("Not a cesma-ng export (ZIP with manifest.json)") from exc
    if manifest.get("format") != FORMAT:
        raise ValidationFailedError("Not a cesma-ng export")
    if manifest.get("format_version") != FORMAT_VERSION:
        raise ValidationFailedError(
            f"Export format {manifest.get('format_version')} is not supported here"
        )
    return manifest


def check_passphrase(manifest: dict[str, Any], passphrase: str) -> Fernet:
    fernet = _fernet(passphrase, base64.b64decode(manifest["salt"]))
    try:
        if fernet.decrypt(manifest["check"].encode()) != CHECK:
            raise InvalidToken
    except InvalidToken as exc:
        raise ValidationFailedError("Wrong passphrase for this export") from exc
    return fernet


def _records(archive: zipfile.ZipFile, table: Table) -> Iterator[dict[str, Any]]:
    name = f"data/{table.name}.jsonl"
    if name not in archive.namelist():
        return
    with archive.open(name) as lines:
        for line in lines:
            if line.strip():
                yield json.loads(line)


def _convert(table: Table) -> Any:
    """Turns a JSON record back into column values (timestamps were written as text)."""
    columns = [c.name for c in table.columns]
    stamps = [c.name for c in table.columns if isinstance(c.type, DateTime)]

    def convert(record: dict[str, Any]) -> dict[str, Any]:
        row = {name: record.get(name) for name in columns if name in record}
        for name in stamps:
            if isinstance(value := row.get(name), str):
                row[name] = ensure_utc(datetime.fromisoformat(value))  # SQLite drops the zone
        return row

    return convert


async def import_data(
    db: AsyncSession, box: SecretBox, path: Path, passphrase: str
) -> dict[str, int]:
    """Replace ALL data of this instance with the export (in one transaction)."""
    manifest = read_manifest(path)
    fernet = check_passphrase(manifest, passphrase)
    conn = await db.connection()
    here = await schema_revision(conn)
    if manifest.get("schema_revision") != here:
        raise ValidationFailedError(
            f"The export is from cesma-ng {manifest.get('app_version')} (database schema "
            f"{manifest.get('schema_revision')}), this instance has schema {here}. "
            "Install the same version on both servers first."
        )

    all_tables = [t for t in Base.metadata.sorted_tables]
    if conn.dialect.name == "postgresql":
        names = ", ".join(f'"{t.name}"' for t in all_tables)
        await db.execute(text(f"TRUNCATE TABLE {names} RESTART IDENTITY CASCADE"))
    else:
        for table in reversed(all_tables):
            await db.execute(table.delete())

    counts: dict[str, int] = {}
    with zipfile.ZipFile(path) as archive:
        for table in tables():
            convert = _convert(table)
            secret_columns = ENCRYPTED.get(table.name, ())
            batch: list[dict[str, Any]] = []
            count = 0
            for record in _records(archive, table):
                row = convert(record)
                for column in secret_columns:
                    if row.get(column):
                        plain = fernet.decrypt(row[column].encode()).decode()
                        row[column] = box.encrypt(plain)
                batch.append(row)
                if len(batch) >= BATCH:
                    await db.execute(table.insert(), batch)
                    count += len(batch)
                    batch = []
            if batch:
                await db.execute(table.insert(), batch)
                count += len(batch)
            counts[table.name] = count

    # waiting or running jobs of the old server would otherwise start here
    await db.execute(
        update(Job)
        .where(Job.status.in_([JobStatus.PENDING, JobStatus.RUNNING]))
        .values(status=JobStatus.FAILED, error="not run (data moved to this server)")
    )
    if conn.dialect.name == "postgresql":
        await _reset_sequences(db)
    return counts


async def _reset_sequences(db: AsyncSession) -> None:
    """New rows must not reuse imported ids (PostgreSQL keeps its counters separately)."""
    for table in Base.metadata.sorted_tables:
        if "id" not in table.columns or not table.columns["id"].primary_key:
            continue
        highest = await db.scalar(select(func.max(table.columns["id"])))
        sequence = f"pg_get_serial_sequence('\"{table.name}\"', 'id')"
        if highest is None:
            await db.execute(text(f"SELECT setval({sequence}, 1, false)"))
        else:
            await db.execute(text(f"SELECT setval({sequence}, {int(highest)})"))


# --- Uploads (two steps in the UI: upload and preview, then import) ---------------------------


def new_upload_path() -> tuple[str, Path]:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    upload_id = secrets.token_hex(16)
    return upload_id, UPLOAD_DIR / f"{upload_id}.zip"


def upload_path(upload_id: str) -> Path:
    if len(upload_id) != 32 or not all(c in "0123456789abcdef" for c in upload_id):
        raise NotFoundError("Upload not found")
    path = UPLOAD_DIR / f"{upload_id}.zip"
    if not path.is_file():
        raise NotFoundError("Upload not found (expired?), please upload the file again")
    return path
