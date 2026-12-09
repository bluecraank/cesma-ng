"""Key figures of a site for the dashboard (one request instead of many)."""

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import ensure_utc, utcnow
from app.domain.switch import PoeStatus, PortKind
from app.models import (
    Backup,
    BackupStatus,
    Client,
    Device,
    LldpNeighbor,
    Notification,
    Port,
    PortEvent,
    PortEventKind,
    SiteVlan,
)
from app.services.access import require_site_access
from app.services.clients import ACTIVE_WINDOW
from app.services.context import Caller
from app.services.reports import BACKUP_STALE_AFTER, UNUSED_AFTER_DAYS
from app.services.uplinks import uplink_port_ids

#: entries per list of problems (the counts stay exact)
ISSUES_LIMIT = 200


async def site_overview(db: AsyncSession, caller: Caller, site_id: int) -> dict[str, Any]:
    require_site_access(caller.user, site_id)
    now = utcnow()
    day_ago = now - timedelta(days=1)
    names: dict[int, str] = dict(
        (await db.execute(select(Device.id, Device.name).where(Device.site_id == site_id)))
        .tuples()
        .all()
    )
    device_ids = list(names)

    ports = (
        (
            await db.execute(
                select(Port).where(Port.device_id.in_(device_ids), Port.kind == PortKind.ETHERNET)
            )
        )
        .scalars()
        .all()
        if device_ids
        else []
    )
    uplinks = await uplink_port_ids(db, site_id=site_id)
    unused_since = now - timedelta(days=UNUSED_AFTER_DAYS)
    access = [p for p in ports if p.id not in uplinks]
    free = sum(
        1
        for p in access
        if not p.oper_up
        and p.admin_up
        and (p.last_change_at is None or ensure_utc(p.last_change_at) < unused_since)
    )
    poe = [p for p in ports if p.poe is not None]

    async def count(stmt: Any) -> int:
        return int((await db.execute(stmt)).scalar_one())

    last_ok = (
        dict(
            (
                await db.execute(
                    select(Backup.device_id, func.max(Backup.created_at))
                    .where(Backup.status == BackupStatus.OK, Backup.device_id.in_(device_ids))
                    .group_by(Backup.device_id)
                )
            )
            .tuples()
            .all()
        )
        if device_ids
        else {}
    )
    stale_before = now - BACKUP_STALE_AFTER

    def port_issue(p: Port, **extra: Any) -> dict[str, Any]:
        return {
            "device_id": p.device_id,
            "device_name": names.get(p.device_id, "?"),
            "port_id": p.id,
            "port": p.name,
            "description": p.description,
            **extra,
        }

    def by_switch(issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
        issues.sort(key=lambda i: (i["device_name"].lower(), i.get("port") or ""))
        return issues[:ISSUES_LIMIT]

    down = [p for p in ports if p.id in uplinks and p.admin_up and not p.oper_up]
    neighbors = await _neighbors(db, [p.id for p in down[:ISSUES_LIMIT]])
    failed = await _failed_backups(db, device_ids, day_ago)
    stale = [
        d for d in device_ids if last_ok.get(d) is None or ensure_utc(last_ok[d]) < stale_before
    ]
    issues = {
        "uplinks_down": by_switch(
            [port_issue(p, neighbor=neighbors.get(p.id), at=p.last_change_at) for p in down]
        ),
        "poe_faults": by_switch([port_issue(p) for p in poe if p.poe is PoeStatus.FAULT]),
        "backups_failed": by_switch(
            [
                {"device_id": d, "device_name": names[d], "at": at, "error": error}
                for d, (at, error) in failed.items()
            ]
        ),
        "backups_stale": by_switch(
            [{"device_id": d, "device_name": names[d], "at": last_ok.get(d)} for d in stale]
        ),
    }

    return {
        "ports": {
            "total": len(ports),
            "up": sum(1 for p in ports if p.oper_up),
            "free": free,
            "uplinks": sum(1 for p in ports if p.id in uplinks),
            "uplinks_down": len(down),
        },
        "poe": {
            "ports": len(poe),
            "delivering": sum(1 for p in poe if p.poe is PoeStatus.DELIVERING),
            "faults": sum(1 for p in poe if p.poe is PoeStatus.FAULT),
        },
        "clients_active": await count(
            select(func.count(Client.id)).where(
                Client.site_id == site_id, Client.last_seen_at >= now - ACTIVE_WINDOW
            )
        ),
        "vlans": await count(select(func.count(SiteVlan.id)).where(SiteVlan.site_id == site_id)),
        "notifications_open": await count(
            select(func.count(Notification.id)).where(
                Notification.site_id == site_id, Notification.acknowledged_at.is_(None)
            )
        ),
        "link_changes_24h": await count(
            select(func.count(PortEvent.id))
            .join(Port, Port.id == PortEvent.port_id)
            .where(
                Port.device_id.in_(device_ids),
                PortEvent.kind.in_([PortEventKind.LINK_UP, PortEventKind.LINK_DOWN]),
                PortEvent.at >= day_ago,
            )
        )
        if device_ids
        else 0,
        "backups": {
            "ok_24h": await count(
                select(func.count(Backup.id)).where(
                    Backup.device_id.in_(device_ids),
                    Backup.status == BackupStatus.OK,
                    Backup.created_at >= day_ago,
                )
            )
            if device_ids
            else 0,
            "failed_24h": await count(
                select(func.count(Backup.id)).where(
                    Backup.device_id.in_(device_ids),
                    Backup.status == BackupStatus.FAILED,
                    Backup.created_at >= day_ago,
                )
            )
            if device_ids
            else 0,
            "stale": len(stale),
        },
        "issues": issues,
    }


async def _neighbors(db: AsyncSession, port_ids: list[int]) -> dict[int, str]:
    """The LLDP neighbour last seen on each port (name of the other switch, else its port)."""
    if not port_ids:
        return {}
    rows = await db.execute(
        select(LldpNeighbor.port_id, LldpNeighbor.system_name, LldpNeighbor.remote_port)
        .where(LldpNeighbor.port_id.in_(port_ids))
        .order_by(LldpNeighbor.id)
    )
    return {port_id: name or remote for port_id, name, remote in rows.tuples() if port_id}


async def _failed_backups(
    db: AsyncSession, device_ids: list[int], since: datetime
) -> dict[int, tuple[datetime, str | None]]:
    """Switches whose last backup in the time failed: when, and why."""
    if not device_ids:
        return {}
    rows = await db.execute(
        select(Backup.device_id, Backup.status, Backup.created_at, Backup.error)
        .where(Backup.device_id.in_(device_ids), Backup.created_at >= since)
        .order_by(Backup.created_at)
    )
    last: dict[int, tuple[BackupStatus, datetime, str | None]] = {}
    for device_id, status, at, error in rows.tuples():
        last[device_id] = (status, at, error)
    return {
        d: (at, error) for d, (status, at, error) in last.items() if status is BackupStatus.FAILED
    }
