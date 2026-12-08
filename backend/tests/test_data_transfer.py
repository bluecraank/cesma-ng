"""Moving an instance: export all data as ZIP and import it on a server with another key."""

import io
import zipfile

from httpx import AsyncClient
from sqlalchemy import select

from app.core.crypto import SecretBox
from app.models import CredentialProfile

PASSPHRASE = "umzug-2026"


async def _instance_with_data(alice: AsyncClient) -> dict[str, int]:
    site = (await alice.post("/sites", json={"name": "HQ"})).json()["id"]
    profile = (
        await alice.post(
            "/credential-profiles",
            json={"name": "default", "api_username": "admin", "api_password": "s3cret"},
        )
    ).json()["id"]
    device = (
        await alice.post(
            "/devices",
            json={
                "name": "sw-core",
                "hostname": "10.0.0.1",
                "model": "aruba_os_switch",
                "site_id": site,
                "credential_profile_id": profile,
            },
        )
    ).json()["id"]
    job = (await alice.post("/jobs", json={"kind": "backup", "site_id": site})).json()["id"]
    return {"site": site, "device": device, "job": job}


async def test_export_and_import_on_another_server(
    alice: AsyncClient, bob: AsyncClient, make_client, app
) -> None:  # type: ignore[no-untyped-def]
    ids = await _instance_with_data(alice)

    assert (await bob.post("/data/export", json={"passphrase": PASSPHRASE})).status_code == 403
    short = await alice.post("/data/export", json={"passphrase": "kurz"})
    assert short.status_code == 422

    r = await alice.post("/data/export", json={"passphrase": PASSPHRASE})
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/zip"
    export = r.content
    with zipfile.ZipFile(io.BytesIO(export)) as archive:
        names = archive.namelist()
        assert "manifest.json" in names and "data/devices.jsonl" in names
        assert "data/user_sessions.jsonl" not in names  # logins stay on the old server
        assert "data/port_counter_samples.jsonl" not in names  # statistics only on request
        assert not any(b"s3cret" in archive.read(name) for name in names)  # secrets encrypted

    # the "new server": its own CESMA_SECRET_KEY, and data that differs from the export
    app.state.secret_box = SecretBox("key-of-the-new-server")
    assert (await alice.delete(f"/devices/{ids['device']}")).status_code == 204

    bad = await alice.post(
        "/data/import/upload", content=b"no zip", headers={"Content-Type": "application/zip"}
    )
    assert bad.status_code == 422
    preview = await alice.post(
        "/data/import/upload", content=export, headers={"Content-Type": "application/zip"}
    )
    assert preview.status_code == 200, preview.text
    info = preview.json()
    assert info["compatible"] and info["created_by"] == "alice"
    assert info["tables"]["devices"] == 1

    wrong = await alice.post(
        "/data/import", json={"upload_id": info["upload_id"], "passphrase": "falsch-123"}
    )
    assert wrong.status_code == 422 and "passphrase" in wrong.text
    assert (await alice.get(f"/devices/{ids['device']}")).status_code == 404  # unchanged

    done = await alice.post(
        "/data/import", json={"upload_id": info["upload_id"], "passphrase": PASSPHRASE}
    )
    assert done.status_code == 200, done.text
    assert done.json()["tables"]["devices"] == 1

    # sessions belong to the old data: log in again
    assert (await alice.get("/devices")).status_code == 401
    again = await make_client("alice")
    assert (await again.get(f"/devices/{ids['device']}")).json()["name"] == "sw-core"
    # secrets are readable with the new key
    async with app.state.database.sessionmaker() as db:
        profile = await db.scalar(select(CredentialProfile))
        assert profile is not None
        assert "s3cret" in SecretBox("key-of-the-new-server").decrypt(profile.secrets_encrypted)
    # a job that was waiting on the old server does not run here
    job = (await again.get(f"/jobs/{ids['job']}")).json()
    assert job["status"] == "failed" and "not run" in job["error"]
    actions = [e["action"] for e in (await again.get("/audit")).json()["items"]]
    assert "data.import" in actions

    # the upload is used up
    reused = await again.post(
        "/data/import", json={"upload_id": info["upload_id"], "passphrase": PASSPHRASE}
    )
    assert reused.status_code == 404
