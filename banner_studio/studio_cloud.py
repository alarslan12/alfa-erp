"""ALFA Banner Studio offline-first cloud archive contract (schema v1).

No network calls, cloud credentials, Firebase rules, or Hosting mutations live here.
Private blobs are SHA-256 addressed; immutable IDs and revision checks form the
transport-neutral boundary for a future *authorized* private remote store.

The local source archive is NEVER deleted, renamed, or overwritten by sync.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from io import BytesIO
import hashlib
import json
import mimetypes
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import tempfile
import uuid
import zipfile

from PIL import Image

SCHEMA = 1
MAX_FILES = 24000
MAX_TOTAL = 9 * 1024**3
MAX_ONE_FILE = 1024**3
MAX_MANIFEST = 10 * 1024**2
HEX = re.compile(r"^[a-f0-9]{64}$")
UUID = re.compile(r"^[a-f0-9]{32}$")
EXCLUDE = {"banner_running.json", "firebase_owner_session.bin",
           "firebase_staff_session.bin", "sync_credentials.json"}
EXTS = {".png", ".jpg", ".jpeg", ".webp"}


class ArchiveError(ValueError):
    pass


class ConflictError(ArchiveError):
    pass


def _utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _hash_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _json_bytes(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def _safe_path(value):
    if not isinstance(value, str) or not value or "\\" in value or "\0" in value:
        raise ArchiveError("Güvenilmeyen arşiv dosya yolu.")
    path = PurePosixPath(value)
    if (path.is_absolute() or len(path.parts) < 1 or
            any(x in ("", ".", "..") for x in value.split("/"))):
        raise ArchiveError("Arşivde geçersiz dosya yolu.")
    allowed = (value == "Son_Calisma.json" or value == "Yayin_Izinleri.json" or
               (path.parts[0] == "Calisma" and len(path.parts) >= 2) or
               (path.parts[0] == "Tasarim_Arsivi" and len(path.parts) >= 3 and
                ((path.parts[1] == "Gorseller") or
                 (path.parts[1] == "Kayitlar" and len(path.parts) >= 4 and
                  UUID.fullmatch(path.parts[2])))))
    if not allowed:
        raise ArchiveError("Arşiv alanı dışında dosya engellendi.")
    return path


def _files(root):
    """Return a sorted list of own user content, never transient auth sessions."""
    base = Path(root).parent
    roots = [Path(root) / "Kayitlar", Path(root) / "Gorseller",
             base / "Calisma"]
    results = []
    for folder in roots:
        if not folder.exists():
            continue
        if folder.is_symlink():
            raise ArchiveError("Sembolik bağlantı arşivlenmez.")
        for current, dirs, files in os.walk(folder, followlinks=False):
            dirs[:] = sorted(d for d in dirs if not (Path(current) / d).is_symlink()
                             and not d.startswith("."))
            for filename in sorted(files):
                path = Path(current) / filename
                if (path.is_symlink() or filename in EXCLUDE or
                        filename.endswith((".tmp", ".lock", ".part")) or
                        filename.startswith(".")):
                    continue
                relative = path.relative_to(base).as_posix()
                _safe_path(relative)
                if path.stat().st_size > MAX_ONE_FILE:
                    raise ArchiveError("Arşivde tek dosya çok büyük: " + relative)
                results.append((relative, path))
    for name in ("Son_Calisma.json", "Yayin_Izinleri.json"):
        path = base / name
        if path.is_file() and not path.is_symlink():
            results.append((name, path))
    if len(results) > MAX_FILES:
        raise ArchiveError("Arşivde çok fazla dosya var.")
    return sorted(results)


def _design_revisions(files, root):
    """Revision changes when any byte inside the same immutable UUID changes."""
    records = {}
    for row in files:
        parts = row["path"].split("/")
        if (len(parts) >= 4 and parts[:2] ==
                ["Tasarim_Arsivi", "Kayitlar"] and UUID.fullmatch(parts[2])):
            records.setdefault(parts[2], []).append((row["path"], row["sha256"]))
    revisions = {}
    for identifier, entries in sorted(records.items()):
        revisions[identifier] = _sha(_json_bytes(sorted(entries)))
    return revisions


def build_manifest(root):
    """Metadata-only scan: zero network and zero edits to the existing archive."""
    root = Path(root)
    files = []
    total = 0
    for relative, path in _files(root):
        size = path.stat().st_size
        total += size
        if total > MAX_TOTAL:
            raise ArchiveError("Arşiv toplam boyutu güvenlik sınırını aşıyor.")
        files.append({"path": relative, "sha256": _hash_file(path),
                      "bytes": size,
                      "mime": mimetypes.guess_type(relative)[0] or "application/octet-stream"})
    revisions = _design_revisions(files, root)
    # A consistent backup fails closed on malformed/missing private records.
    records = {}
    for identifier in revisions:
        folder = root / "Kayitlar" / identifier
        manifest_path = folder / "kayit.json"
        if not manifest_path.is_file():
            raise ArchiveError("Tasarım kaydı eksik: " + identifier)
        try:
            item = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ArchiveError("Tasarım bilgisi bozuk: " + identifier) from exc
        if item.get("id") != identifier:
            raise ArchiveError("Tasarım UUID uyuşmazlığı: " + identifier)
        records[identifier] = {"uuid": identifier, "revision": revisions[identifier],
                               "updatedAt": item.get("updated_at",item.get("created_at","")),
                               "deleted": False}
    return {"schema": SCHEMA, "createdAt": _utc(), "files": files,
            "designs": revisions, "designRecords": records,
            "totalBytes": total,
            "uniqueBlobs": len({f["sha256"] for f in files})}


def _validated_manifest(value):
    if (not isinstance(value, dict) or value.get("schema") != SCHEMA or
            not isinstance(value.get("files"), list) or
            len(value["files"]) > MAX_FILES or
            not isinstance(value.get("designs"), dict)):
        raise ArchiveError("Yedek manifest sürümü veya biçimi geçersiz.")
    seen, total = set(), 0
    for item in value["files"]:
        if not isinstance(item, dict):
            raise ArchiveError("Manifest dosya kaydı geçersiz.")
        name = item.get("path")
        _safe_path(name)
        if name in seen:
            raise ArchiveError("Yedek manifest içinde yinelenen yol.")
        seen.add(name)
        digest, size = item.get("sha256"), item.get("bytes")
        if not isinstance(digest, str) or not HEX.fullmatch(digest):
            raise ArchiveError("Dosya SHA-256 geçersiz.")
        mime = item.get("mime", "application/octet-stream")
        if not isinstance(mime, str) or len(mime)>120 or any(ord(c)<32 for c in mime):
            raise ArchiveError("Dosya MIME türü geçersiz.")
        if type(size) is not int or size < 0 or size > MAX_ONE_FILE:
            raise ArchiveError("Dosya boyutu geçersiz.")
        total += size
        if total > MAX_TOTAL:
            raise ArchiveError("Yedek boyutu güvenlik sınırını aşıyor.")
    if value.get("totalBytes") != total:
        raise ArchiveError("Manifest toplam boyutu tutarsız.")
    if value["designs"] != _design_revisions(value["files"], None):
        raise ArchiveError("Tasarım revizyonları manifest ile uyuşmuyor.")
    records = value.get("designRecords")
    if records is not None:
        if not isinstance(records, dict) or set(records) != set(value["designs"]):
            raise ArchiveError("Tasarım kayıt haritası geçersiz.")
        for identifier, rec in records.items():
            if (not isinstance(rec, dict) or rec.get("uuid") != identifier
                    or rec.get("revision") != value["designs"][identifier]
                    or rec.get("deleted") is not False):
                raise ArchiveError("Tasarım UUID/revizyon bilgisi hatalı.")
    return value


def _zip_manifest(archive):
    try:
        info = archive.getinfo("manifest.json")
        if info.file_size > MAX_MANIFEST:
            raise ArchiveError("Yedek manifesti çok büyük.")
        manifest = json.loads(archive.read(info))
        return _validated_manifest(manifest)
    except (KeyError, json.JSONDecodeError) as exc:
        raise ArchiveError("Yedek manifesti okunamadı.") from exc


def verify_backup(source):
    """Validate all blob checksums and bounded archive members before restore."""
    with zipfile.ZipFile(source) as archive:
        # Validate declared sizes before decompressing untrusted input.
        manifest = _zip_manifest(archive)
        wanted = {"manifest.json"} | {"blobs/" + f["sha256"] for f in manifest["files"]}
        if set(archive.namelist()) != wanted:
            raise ArchiveError("Yedekte eksik veya fazladan dosya var.")
        if len(archive.namelist()) != len(wanted):
            raise ArchiveError("ZIP içinde yinelenen dosya adı.")
        declared = {}
        for row in manifest["files"]:
            if row["sha256"] in declared and declared[row["sha256"]] != row["bytes"]:
                raise ArchiveError("Aynı hash için farklı dosya boyutu bildirildi.")
            declared[row["sha256"]] = row["bytes"]
        for digest, size in declared.items():
            member = archive.getinfo("blobs/" + digest)
            if member.file_size != size or member.file_size > MAX_ONE_FILE:
                raise ArchiveError("Yedekte dosya boyutu farklı.")
            h = hashlib.sha256()
            with archive.open(member) as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    h.update(block)
            if h.hexdigest() != digest:
                raise ArchiveError("Yedek blob SHA-256 uyuşmuyor.")
        return manifest


def make_backup(root, target):
    """Content-addressed, fully verified, atomic local backup; originals untouched."""
    root, target = Path(root), Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ArchiveError("Mevcut yedeğin üzerine yazılmıyor.")
    manifest = build_manifest(root)
    by_hash = {row["sha256"]: root.parent / row["path"] for row in manifest["files"]}
    with tempfile.NamedTemporaryFile(prefix=".alfa-cloud-", suffix=".zip",
                                     dir=target.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_STORED,
                             allowZip64=True) as output:
            output.writestr("manifest.json", _json_bytes(manifest))
            for digest, source in sorted(by_hash.items()):
                if source.is_symlink() or _hash_file(source) != digest:
                    raise ArchiveError("Yedek alınırken dosya değişti: " + source.name)
                output.write(source, "blobs/" + digest)
                if _hash_file(source) != digest:
                    raise ArchiveError("Yedek alınırken dosya değişti: " + source.name)
        verify_backup(temp)
        os.replace(temp, target)
        return {"filename": target.name, "files": len(manifest["files"]),
                "uniqueBlobs": manifest["uniqueBlobs"],
                "totalBytes": manifest["totalBytes"],
                "designs": len(manifest["designs"])}
    finally:
        temp.unlink(missing_ok=True)


def restore_backup(source, root):
    """Non-destructive restore. Existing differing paths block the whole operation."""
    root = Path(root)
    manifest = verify_backup(source)
    pending, conflict, skipped = [], [], 0
    for row in manifest["files"]:
        target = root.parent.joinpath(*_safe_path(row["path"]).parts)
        if target.is_symlink() or any(p.is_symlink() for p in target.parents):
            raise ArchiveError("Sembolik bağlantıya geri yükleme engellendi.")
        if target.exists():
            if target.is_file() and _hash_file(target) == row["sha256"]:
                skipped += 1
            else:
                conflict.append(row["path"])
        else:
            pending.append((row, target))
    if conflict:
        return {"restored": 0, "unchanged": skipped, "conflicts": conflict[:100],
                "blocked": True}
    with zipfile.ZipFile(source) as archive:
        for row, target in pending:
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                raise ConflictError("Geri yükleme sırasında dosya değişti.")
            with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".restore-",
                                             delete=False) as tmp:
                temp = Path(tmp.name)
                try:
                    with archive.open("blobs/" + row["sha256"]) as stored:
                        h = hashlib.sha256()
                        while True:
                            block = stored.read(1024 * 1024)
                            if not block:
                                break
                            tmp.write(block)
                            h.update(block)
                    tmp.flush()
                    if h.hexdigest() != row["sha256"]:
                        raise ArchiveError("Geri yükleme doğrulaması başarısız.")
                except Exception:
                    temp.unlink(missing_ok=True)
                    raise
            try:
                # Exclusive target creation: a concurrent device/process is not overwritten.
                with target.open("xb") as destination, temp.open("rb") as staged:
                    for data in iter(lambda: staged.read(1024 * 1024), b""):
                        destination.write(data)
            finally:
                temp.unlink(missing_ok=True)
    return {"restored": len(pending), "unchanged": skipped, "conflicts": [],
            "blocked": False, "designs": len(manifest["designs"])}


def plan_revisions(local, remote, last_synced):
    """Plan on immutable UUIDs; never silently resolve divergent revisions."""
    for mapping in (local, remote, last_synced):
        if not isinstance(mapping, dict):
            raise ArchiveError("Revizyon haritası geçersiz.")
        if any(not UUID.fullmatch(str(key)) or
               not HEX.fullmatch(str(value)) for key, value in mapping.items()):
            raise ArchiveError("UUID veya revizyon geçersiz.")
    plan = {"upload": [], "download": [], "skip": [], "conflict": []}
    for identifier in sorted(set(local) | set(remote)):
        left, right, base = (mapping.get(identifier) for mapping in
                             (local, remote, last_synced))
        if left == right:
            plan["skip"].append(identifier)
        elif left == base and right != base:
            plan["download"].append(identifier)
        elif right == base and left != base:
            plan["upload"].append(identifier)
        else:
            plan["conflict"].append(identifier)
    return plan


def design_revision(root, identifier):
    """Hash one archived UUID without rescanning thousands of unrelated covers."""
    if not UUID.fullmatch(str(identifier)):
        raise ArchiveError("Geçersiz tasarım UUID.")
    folder = Path(root) / "Kayitlar" / identifier
    if not (folder / "kayit.json").is_file():
        raise ArchiveError("Tasarım arşivde bulunamadı.")
    entries = []
    for path in sorted(folder.iterdir()):
        if (path.is_symlink() or not path.is_file() or
                path.name.startswith(".") or path.name.endswith(".tmp")):
            continue
        entries.append(("Tasarim_Arsivi/Kayitlar/" + identifier +
                        "/" + path.name, _hash_file(path)))
    return _sha(_json_bytes(sorted(entries)))


def approve_publish(root, identifier, group_id):
    """Explicit opt-in. Never auto-upload; public publisher is a separate service."""
    if not UUID.fullmatch(str(identifier)):
        raise ArchiveError("Geçersiz tasarım UUID.")
    group_id = str(group_id).strip()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", group_id):
        raise ArchiveError("Katalog grup kimliği geçersiz.")
    revision = design_revision(root, identifier)
    file = Path(root).parent / "Yayin_Izinleri.json"
    try:
        approvals = json.loads(file.read_text(encoding="utf-8"))
        if not isinstance(approvals, dict):
            raise ValueError()
    except (OSError, ValueError):
        approvals = {}
    approvals[identifier] = {"revision": revision, "groupId": group_id,
                             "approvedAt": _utc()}
    file.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=file.parent,prefix=".approval-",
                                     mode="w",encoding="utf-8",delete=False) as out:
        temp = Path(out.name)
        json.dump(approvals,out,ensure_ascii=False,indent=2)
    os.replace(temp,file)
    return approvals[identifier]


def eligible_publications(root):
    """Expose *only* explicitly approved and still-current entries."""
    file = Path(root).parent / "Yayin_Izinleri.json"
    if not file.is_file():
        return []
    approvals = json.loads(file.read_text(encoding="utf-8"))
    entries = []
    for identifier, approved in sorted(approvals.items()):
        if not UUID.fullmatch(str(identifier)) or not isinstance(approved,dict):
            continue
        try:
            current=design_revision(root,identifier)
        except (ArchiveError,OSError):
            continue
        if current == approved.get("revision"):
            record = Path(root) / "Kayitlar" / identifier
            meta = json.loads((record / "kayit.json").read_text(encoding="utf-8"))
            entries.append({"uuid": identifier, "revision": current,
                            "title": meta.get("title", ""), "groupId": approved["groupId"]})
    return entries


def publication_payload(root, identifier, verified_approval=None):
    """Private, publisher-only envelope: no project, cover, token or local paths."""
    approved = (verified_approval if verified_approval is not None else
                next((e for e in eligible_publications(root) if e["uuid"] == identifier), None))
    if approved is not None and approved.get("uuid") != identifier:
        raise ArchiveError("Yayın onayı UUID uyuşmuyor.")
    if not approved:
        raise ArchiveError("Yayın izni yok veya tasarım onaydan sonra değişmiş.")
    folder = Path(root) / "Kayitlar" / identifier
    meta = json.loads((folder / "kayit.json").read_text(encoding="utf-8"))
    original = folder / ("afis.jpg" if meta.get("format")=="jpg" else "afis.png")
    with Image.open(original) as image:
        rgb = image.convert("RGB")
        full = BytesIO()
        rgb.save(full, format="WEBP", quality=84, method=4)
        rgb.thumbnail((520, 700), Image.Resampling.LANCZOS)
        thumb = BytesIO()
        rgb.save(thumb, format="WEBP", quality=78, method=4)
    full_bytes, thumb_bytes = full.getvalue(), thumb.getvalue()
    return {"metadata": {**approved, "fullSha256": _sha(full_bytes),
                         "thumbSha256": _sha(thumb_bytes),
                         "mime": "image/webp"},
            "full": full_bytes, "thumb": thumb_bytes}


def revoke_publish(root, identifier):
    """Remove *local* export permission only; no remote Hosting action."""
    if not UUID.fullmatch(str(identifier)):
        raise ArchiveError("Geçersiz tasarım UUID.")
    file = Path(root).parent / "Yayin_Izinleri.json"
    if not file.is_file():
        return False
    approvals = json.loads(file.read_text(encoding="utf-8"))
    if identifier not in approvals:
        return False
    del approvals[identifier]
    with tempfile.NamedTemporaryFile(dir=file.parent, prefix=".approval-",
                                     mode="w", encoding="utf-8", delete=False) as out:
        temp = Path(out.name)
        json.dump(approvals, out, ensure_ascii=False, indent=2)
    os.replace(temp, file)
    return True


def make_publication_package(root, identifiers, target):
    """Explicit, *offline* handoff to an authorized publisher; not a live deploy.

    Only webp previews/full posters and their public metadata are included.
    Never include a project JSON, original cover, authorization or local path.
    """
    if not isinstance(identifiers, list) or not 1 <= len(identifiers) <= 1000:
        raise ArchiveError("Bir ile bin arasında onaylı afiş seçilmeli.")
    if len(set(identifiers)) != len(identifiers):
        raise ArchiveError("Yinelenen afiş UUID.")
    approved = {e["uuid"]: e for e in eligible_publications(root)}
    if any(identifier not in approved for identifier in identifiers):
        raise ArchiveError("En az bir afiş onaylanmamış veya sonradan değiştirilmiş.")
    target = Path(target)
    if target.exists():
        raise ArchiveError("Önceki yayın paketi silinmez veya değiştirilmez.")
    target.parent.mkdir(parents=True, exist_ok=True)
    payloads = []
    for identifier in identifiers:
        payloads.append(publication_payload(root, identifier, approved[identifier]))
    with tempfile.NamedTemporaryFile(prefix=".publisher-", suffix=".zip",
                                     dir=target.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_STORED,
                             allowZip64=True) as archive:
            items = []
            for item in payloads:
                metadata = item["metadata"]
                identifier = metadata["uuid"]
                thumb_name = "media/" + identifier + ".thumb.webp"
                full_name = "media/" + identifier + ".full.webp"
                archive.writestr(thumb_name, item["thumb"])
                archive.writestr(full_name, item["full"])
                items.append({**metadata, "thumbFile": thumb_name, "fullFile": full_name})
            archive.writestr("catalog-publisher-manifest.json",
                             _json_bytes({"schema": SCHEMA, "items": items}))
        os.replace(temp, target)
        return {"filename": target.name, "approved": len(payloads),
                "path": str(target)}
    finally:
        temp.unlink(missing_ok=True)
