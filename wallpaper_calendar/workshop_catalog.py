"""Wallpaper Engine 创意工坊（AppID 431960）真实壁纸推荐目录。

数据来源分两层：
1. 随程序打包的 `packs/winter-workshop/winter_seed.json`：已通过 Steam 官方
   GetPublishedFileDetails 接口核实过的真实冬日工坊作品（含真实预览图）。
2. 运行时按需刷新：Steam 社区搜索 `searchtext=winter` + 官方详情接口，成功则
   更新本地缓存；公司/受限网络访问失败时静默保留第 1 层，绝不生成假壁纸。
"""

from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

STEAM_APP_ID = "431960"
WORKSHOP_SEARCH_URL = "https://steamcommunity.com/workshop/browse/"
STEAM_DETAILS_URL = "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/"
_ID_RE = re.compile(r"(?:sharedfiles|workshop)/filedetails/\?id=(\d+)")
_GENERIC_TAGS = {"wallpaper", "everyone", "other resolution", "scene", "video", "web", "application"}


def _kind_from_tags(tags: list[str], fallback: str = "") -> str:
    lowered = {t.lower() for t in tags}
    if "video" in lowered:
        return "video"
    if "web" in lowered:
        return "web"
    if "scene" in lowered:
        return "scene"
    if "application" in lowered:
        return "application"
    return fallback if fallback in ("scene", "video", "web", "application") else "scene"


def _normalize(raw: dict[str, Any], base_dir: Path | None = None) -> dict[str, Any] | None:
    wid = str(raw.get("id") or raw.get("publishedfileid") or "").strip()
    title = str(raw.get("title") or "").strip()
    if not wid or not title:
        return None
    tags_raw = raw.get("tags") or []
    tags: list[str] = []
    for t in tags_raw:
        if isinstance(t, dict):
            t = t.get("tag", "")
        t = str(t).strip()
        if t:
            tags.append(t)
    preview_file = str(raw.get("preview_file") or "").strip()
    preview_path: Path | None = None
    if preview_file:
        p = Path(preview_file)
        if not p.is_absolute() and base_dir is not None:
            p = base_dir / p
        if p.is_file():
            preview_path = p
    try:
        subs = int(raw.get("subscriptions") or 0)
    except (TypeError, ValueError):
        subs = 0
    try:
        size = int(raw.get("file_size") or raw.get("size") or 0)
    except (TypeError, ValueError):
        size = 0
    return {
        "id": wid,
        "title": title,
        "type": _kind_from_tags(tags, str(raw.get("type") or "")),
        "tags": tags,
        "subscriptions": subs,
        "file_size": size,
        "preview_url": str(raw.get("preview_url") or "").strip(),
        "preview_path": preview_path,
        "creator": str(raw.get("creator") or ""),
        "time_created": int(raw.get("time_created") or 0),
        "short_description": str(raw.get("short_description") or ""),
    }


def load_bundled(base_dir: Path | str) -> list[dict[str, Any]]:
    """读取随程序打包的真实冬日工坊推荐（不含任何内置占位图）。"""
    root = Path(base_dir) / "packs" / "winter-workshop"
    seed = root / "winter_seed.json"
    if not seed.is_file():
        return []
    try:
        data = json.loads(seed.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    items: list[dict[str, Any]] = []
    if isinstance(data, list):
        for raw in data:
            if isinstance(raw, dict):
                norm = _normalize(raw, root)
                if norm:
                    items.append(norm)
    return items


def cache_path(data_dir: Path | str) -> Path:
    return Path(data_dir) / "winter_online.json"


def load_cached(data_dir: Path | str) -> list[dict[str, Any]]:
    path = cache_path(data_dir)
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    items: list[dict[str, Any]] = []
    for raw in data if isinstance(data, list) else []:
        if isinstance(raw, dict):
            norm = _normalize(raw)
            if norm:
                items.append(norm)
    return items


def save_cached(data_dir: Path | str, items: list[dict[str, Any]]) -> None:
    path = cache_path(data_dir)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        serial = []
        for it in items:
            rec = dict(it)
            rec["preview_file"] = str(rec.get("preview_path") or "")
            rec.pop("preview_path", None)
            serial.append(rec)
        path.write_text(json.dumps(serial, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def load_winter_catalog(base_dir: Path | str, data_dir: Path | str) -> list[dict[str, Any]]:
    """合并内置核实推荐与本地在线缓存，按工坊 ID 去重（缓存优先，内容更新）。"""
    merged: dict[str, dict[str, Any]] = {}
    for it in load_bundled(base_dir):
        merged[it["id"]] = it
    for it in load_cached(data_dir):
        merged[it["id"]] = it
    return list(merged.values())


def _http_text(url: str, timeout: float, data: bytes | None = None, headers: dict[str, str] | None = None) -> str:
    req_headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
        )
    }
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    return raw.decode("utf-8", errors="ignore")


def search_workshop_ids(keyword: str = "winter", limit: int = 12, timeout: float = 5.0) -> list[str]:
    query = urllib.parse.urlencode({
        "appid": STEAM_APP_ID,
        "searchtext": keyword,
        "browsesort": "trend",
        "section": "readytouseitems",
    })
    html = _http_text(f"{WORKSHOP_SEARCH_URL}?{query}", timeout=timeout)
    ids: list[str] = []
    for wid in _ID_RE.findall(html):
        if wid not in ids:
            ids.append(wid)
        if len(ids) >= limit:
            break
    return ids


def fetch_details(ids: list[str], timeout: float = 5.0) -> list[dict[str, Any]]:
    if not ids:
        return []
    fields: list[tuple[str, str]] = [("itemcount", str(len(ids)))]
    fields += [(f"publishedfileids[{i}]", wid) for i, wid in enumerate(ids)]
    body = urllib.parse.urlencode(fields).encode("utf-8")
    text = _http_text(
        STEAM_DETAILS_URL,
        timeout=timeout,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    payload = json.loads(text)
    details = (payload.get("response") or {}).get("publishedfiledetails") or []
    return [d for d in details if isinstance(d, dict) and d.get("result") == 1 and not d.get("banned")]


def refresh_online_catalog(
    data_dir: Path | str,
    keyword: str = "winter",
    *,
    limit: int = 12,
    timeout: float = 5.0,
) -> list[dict[str, Any]]:
    """在线刷新真实冬日工坊推荐，成功则写入缓存并返回；网络不可用时返回空列表。"""
    ids: list[str] = []
    details: list[dict[str, Any]] = []
    keywords = [keyword] + [w for w in ("snow", "冬日", "雪景") if w != keyword]
    for kw in keywords:
        try:
            ids = search_workshop_ids(kw, limit=limit, timeout=timeout)
        except Exception:
            ids = []
        if not ids:
            continue
        try:
            details = fetch_details(ids, timeout=timeout)
        except Exception:
            details = []
        if details:
            break
    if not details:
        return []
    cache_dir = Path(data_dir) / "winter_previews"
    cache_dir.mkdir(parents=True, exist_ok=True)
    items: list[dict[str, Any]] = []
    for raw in details:
        wid = str(raw.get("publishedfileid") or "").strip()
        if not wid:
            continue
        preview_url = str(raw.get("preview_url") or "").strip()
        local_preview: Path | None = None
        if preview_url:
            dst = cache_dir / f"winter_{wid}.jpg"
            if not dst.is_file():
                try:
                    req = urllib.request.Request(
                        preview_url,
                        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
                    )
                    with urllib.request.urlopen(req, timeout=timeout) as resp:
                        blob = resp.read()
                    if blob and len(blob) <= 12 * 1024 * 1024:
                        dst.write_bytes(blob)
                except Exception:
                    pass
            if dst.is_file():
                local_preview = dst
        norm = _normalize({
            "id": wid,
            "title": raw.get("title", ""),
            "tags": raw.get("tags", []),
            "subscriptions": raw.get("subscriptions", 0),
            "file_size": raw.get("file_size", 0),
            "preview_url": preview_url,
            "preview_file": str(local_preview) if local_preview else "",
            "creator": raw.get("creator", ""),
            "time_created": raw.get("time_created", 0),
            "short_description": raw.get("short_description", ""),
        })
        if norm:
            items.append(norm)
    if items:
        save_cached(data_dir, items)
        return items
    return []


def cache_is_fresh(data_dir: Path | str, max_age_hours: float = 24.0) -> bool:
    path = cache_path(data_dir)
    try:
        return time.time() - path.stat().st_mtime <= max_age_hours * 3600
    except OSError:
        return False


def _attempt_marker(data_dir: Path | str) -> Path:
    return Path(data_dir) / "winter_online_attempt.txt"


def mark_attempt(data_dir: Path | str) -> None:
    try:
        p = _attempt_marker(data_dir)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(str(int(time.time())), encoding="utf-8")
    except OSError:
        pass


def recent_attempt(data_dir: Path | str, hours: float = 6.0) -> bool:
    try:
        ts = int(_attempt_marker(data_dir).read_text(encoding="utf-8").strip() or "0")
    except (OSError, ValueError):
        return False
    return time.time() - ts <= hours * 3600