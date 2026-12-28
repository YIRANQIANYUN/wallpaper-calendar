"""壁纸包（Pack）加载与选图。"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


class PackError(ValueError):
    """壁纸包格式错误。"""


@dataclass
class Pack:
    id: str
    title: str
    directory: Path
    wallpapers: list[Path]
    description: str = ""
    tags: list[str] = field(default_factory=list)
    cover: Path | None = None
    color: str | None = None


def load_packs(packs_dir: Path | str) -> dict[str, Pack]:
    """扫描 packs_dir 下每个带 manifest.json 的子目录，返回 {pack_id: Pack}。"""
    packs_dir = Path(packs_dir)
    packs: dict[str, Pack] = {}
    if not packs_dir.exists():
        return packs

    for sub in sorted(packs_dir.iterdir()):
        if not sub.is_dir():
            continue
        manifest = sub / "manifest.json"
        if not manifest.exists():
            continue
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise PackError(f"{manifest} 不是合法 JSON：{exc}") from exc

        pack_id = str(data.get("name") or sub.name)
        files: list[Path] = []
        entries = data.get("wallpapers")
        if entries:
            for item in entries:
                candidate = sub / str(item)
                if candidate.exists():
                    files.append(candidate)
        else:
            files = [
                p for p in sorted(sub.iterdir())
                if p.is_file() and p.suffix.lower() in IMAGE_EXTS
            ]
        if not files:
            continue

        cover = None
        if data.get("cover"):
            candidate = sub / str(data["cover"])
            if candidate.exists():
                cover = candidate

        packs[pack_id] = Pack(
            id=pack_id,
            title=str(data.get("title") or pack_id),
            directory=sub,
            wallpapers=files,
            description=str(data.get("description") or ""),
            tags=[str(t) for t in data.get("tags", [])],
            cover=cover,
            color=data.get("color"),
        )

    return packs


def pick_wallpaper(pack: Pack, seed: str) -> Path:
    """按 seed 确定性地从壁纸包里选一张图（同一天始终得到同一张）。"""
    rng = random.Random(seed)
    return pack.wallpapers[rng.randrange(len(pack.wallpapers))]