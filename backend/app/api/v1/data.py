"""Moving an instance: export all data as ZIP, import it on another server (super admins)."""

import asyncio
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.api.deps import CallerDep, Db, csrf_guard, get_secret_box
from app.core.crypto import SecretBox
from app.core.db import utcnow
from app.models import AuditLevel
from app.schemas import DataExportIn, DataImportIn, DataImportPreview
from app.services import audit
from app.services import data_transfer as transfer
from app.services.access import require_superadmin
from app.services.audit import Actor

router = APIRouter(prefix="/data", tags=["administration"], dependencies=[Depends(csrf_guard)])

Box = Annotated[SecretBox, Depends(get_secret_box)]


def _app_version(request: Request) -> str:
    return str(request.app.version)


@router.post("/export", response_class=FileResponse)
async def export_data(
    body: DataExportIn,
    request: Request,
    db: Db,
    caller: CallerDep,
    box: Box,
) -> FileResponse:
    """All data as one ZIP file; secrets in it are encrypted with the given passphrase."""
    require_superadmin(caller.user)
    _, path = transfer.new_upload_path()
    try:
        manifest = await transfer.export_data(
            db,
            box,
            path,
            passphrase=body.passphrase,
            include_statistics=body.include_statistics,
            created_by=caller.user.username,
            app_version=_app_version(request),
        )
    except Exception:
        await asyncio.to_thread(path.unlink, missing_ok=True)
        raise
    await audit.record(
        db,
        caller.actor,
        "data.export",
        f"All data exported ({sum(manifest['tables'].values())} rows)",
        level=AuditLevel.WARNING,
    )
    await db.commit()
    return FileResponse(
        path,
        media_type="application/zip",
        filename=f"cesma-export_{utcnow():%Y-%m-%d_%H%M}.zip",
        background=BackgroundTask(path.unlink, missing_ok=True),
    )


@router.post("/import/upload", response_model=DataImportPreview)
async def upload_import(request: Request, db: Db, caller: CallerDep) -> object:
    """Step 1: the ZIP file as request body. Answers what it contains; nothing is changed yet."""
    require_superadmin(caller.user)
    upload_id, path = transfer.new_upload_path()
    with path.open("wb") as out:
        async for chunk in request.stream():
            out.write(chunk)
    try:
        manifest = transfer.read_manifest(path)
    except Exception:
        await asyncio.to_thread(path.unlink, missing_ok=True)
        raise
    return _preview(upload_id, manifest, await transfer.schema_revision(await db.connection()))


def _preview(upload_id: str, manifest: dict[str, Any], here: str | None) -> dict[str, Any]:
    return {
        "upload_id": upload_id,
        "app_version": manifest.get("app_version") or "",
        "created_at": manifest.get("created_at"),
        "created_by": manifest.get("created_by") or "",
        "statistics": bool(manifest.get("statistics")),
        "schema_revision": manifest.get("schema_revision"),
        "current_schema_revision": here,
        "compatible": manifest.get("schema_revision") == here,
        "tables": manifest.get("tables") or {},
    }


@router.post("/import")
async def run_import(
    body: DataImportIn,
    db: Db,
    caller: CallerDep,
    box: Box,
) -> dict[str, dict[str, int]]:
    """Step 2: replace ALL data of this instance with the uploaded export. Everyone is logged
    out (the sessions belong to the old data); log in again afterwards."""
    require_superadmin(caller.user)
    path: Path = transfer.upload_path(body.upload_id)
    username = caller.user.username
    # the user ids of the old data may belong to someone else now: audit by name only
    actor = Actor(user_id=None, name=username, ip_address=caller.ip_address)
    counts = await transfer.import_data(db, box, path, body.passphrase)
    await audit.record(
        db,
        actor,
        "data.import",
        f"All data replaced by an import ({sum(counts.values())} rows), started by {username}",
        level=AuditLevel.WARNING,
    )
    await db.commit()
    await asyncio.to_thread(path.unlink, missing_ok=True)
    return {"tables": counts}
