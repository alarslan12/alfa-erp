"""Transport-neutral, opt-in private-cloud synchronization engine.

A remote adapter must implement:
 - get_manifest() -> (manifest-or-None, opaque ETag)
 - has_blob(sha256) -> bool
 - put_blob(sha256, bytes)  [must verify SHA-256 server-side before success]
 - get_blob(sha256) -> bytes
 - put_manifest_if_match(manifest, expected_etag) -> bool

The adapter is intentionally not configured in production. Firebase Storage
requires Blaze and private Auth/Rules approval; no implicit network fallback.
All writes are conditional, with immutable content-addressed assets.
"""
from __future__ import annotations

from pathlib import Path
import json
import os
import tempfile
import zipfile

import studio_cloud as cloud


def _group(path):
    parts = cloud._safe_path(path).parts
    if len(parts) >= 4 and parts[:2] == ("Tasarim_Arsivi", "Kayitlar"):
        return parts[2]
    return None


def _canonical(manifest):
    if manifest is None:
        return {"schema": cloud.SCHEMA, "files": [], "designs": {},
                "totalBytes": 0, "uniqueBlobs": 0}
    return cloud._validated_manifest(manifest)


def _compose(base, local, plan):
    """Merge only changed UUIDs; never erase other devices' archive records."""
    selected = set(plan["upload"])
    if plan["conflict"] or plan["download"]:
        raise cloud.ConflictError("Uzak değişiklik veya cihaz çakışması var.")
    current = {}
    for row in base["files"]:
        if _group(row["path"]) not in selected:
            current[row["path"]] = row.copy()
    for row in local["files"]:
        group = _group(row["path"])
        if group is not None and group not in selected:
            continue
        old = current.get(row["path"])
        if group is None and old is not None and old["sha256"] != row["sha256"]:
            raise cloud.ConflictError("Ortak Excel/kapak/ayar dosyası cihazlar arasında değişmiş: " +
                                      row["path"])
        current[row["path"]] = row.copy()
    ordered = [current[name] for name in sorted(current)]
    designs = cloud._design_revisions(ordered, None)
    records = {}
    for uuid, revision in designs.items():
        original = ((local.get("designRecords") or {}).get(uuid) if uuid in selected
                    else (base.get("designRecords") or {}).get(uuid))
        records[uuid] = {**(original or {}), "uuid": uuid,
                         "revision": revision, "deleted": False}
    return {"schema": cloud.SCHEMA, "createdAt": cloud._utc(),
            "files": ordered, "designs": designs, "designRecords": records,
            "totalBytes": sum(x["bytes"] for x in ordered),
            "uniqueBlobs": len({x["sha256"] for x in ordered})}


def push_if_unchanged(root, backend, last_synced):
    """Idempotent upload; blobs first, CAS manifest last, never delete remotely."""
    local = cloud.build_manifest(root)
    remote, etag = backend.get_manifest()
    base = _canonical(remote)
    plan = cloud.plan_revisions(local["designs"], base["designs"], last_synced)
    if plan["conflict"] or plan["download"]:
        return {"blocked": True, "plan": plan, "uploadedBlobs": 0}
    merged = _compose(base, local, plan)
    if merged["files"] == base["files"] and merged["designs"] == base["designs"]:
        return {"blocked": False, "plan": plan, "uploadedBlobs": 0,
                "manifestChanged": False}
    staged = {row["sha256"]: row for row in merged["files"]}
    # All referenced hashes must already exist remotely or in local snapshot.
    available = {row["sha256"]: row for row in local["files"]}
    uploaded = 0
    for sha in sorted(staged):
        if backend.has_blob(sha):
            continue
        row = available.get(sha)
        if row is None:
            raise cloud.ArchiveError("Uzak manifestte eksik blob: " + sha)
        path = Path(root).parent.joinpath(*cloud._safe_path(row["path"]).parts)
        if path.is_symlink() or cloud._hash_file(path) != sha:
            raise cloud.ArchiveError("Yükleme sırasında içerik değişti.")
        raw = path.read_bytes()
        if cloud._sha(raw) != sha:
            raise cloud.ArchiveError("Gönderilen blob SHA-256 geçersiz.")
        backend.put_blob(sha, raw)
        if not backend.has_blob(sha):
            raise cloud.ArchiveError("Sunucu blob'u doğrulamadı.")
        uploaded += 1
    cloud._validated_manifest(merged)
    if not backend.put_manifest_if_match(merged, etag):
        raise cloud.ConflictError("Uzak manifest değişti; otomatik üzerine yazılmadı.")
    return {"blocked": False, "plan": plan, "uploadedBlobs": uploaded,
            "manifestChanged": True, "lastSynced": merged["designs"]}


def pull_missing_only(root, backend, last_synced):
    """Restore remote-only revisions through the same verified ZIP path.

    Any local edit or same-path overwrite is blocked for manual resolution.
    """
    remote, _etag = backend.get_manifest()
    manifest = _canonical(remote)
    local = cloud.build_manifest(root)
    plan = cloud.plan_revisions(local["designs"], manifest["designs"], last_synced)
    if plan["conflict"] or plan["upload"]:
        return {"blocked": True, "plan": plan}
    wanted_ids = set(plan["download"])
    if not wanted_ids:
        return {"blocked": False, "plan": plan, "restored": 0}
    # Include immutable shared assets and settings. Existing differing files
    # stop the operation in restore_backup's full preflight.
    files = [f for f in manifest["files"]
             if _group(f["path"]) is None or _group(f["path"]) in wanted_ids]
    part = {"schema": cloud.SCHEMA, "files": files,
            "designs": cloud._design_revisions(files, None),
            "totalBytes": sum(f["bytes"] for f in files),
            "uniqueBlobs": len({f["sha256"] for f in files})}
    with tempfile.NamedTemporaryFile(prefix=".cloud-restore-",suffix=".zip",
                                     delete=False) as tempfile_obj:
        temp = Path(tempfile_obj.name)
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_STORED) as output:
            output.writestr("manifest.json",cloud._json_bytes(part))
            for sha in sorted({row["sha256"] for row in files}):
                data = backend.get_blob(sha)
                if cloud._sha(data) != sha:
                    raise cloud.ArchiveError("Uzak blob doğrulanamadı: " + sha)
                output.writestr("blobs/" + sha, data)
        restored = cloud.restore_backup(temp, root)
        return {**restored, "plan": plan,
                "lastSynced": manifest["designs"] if not restored["blocked"] else last_synced}
    finally:
        temp.unlink(missing_ok=True)
