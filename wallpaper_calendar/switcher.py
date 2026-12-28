"""Windows 桌面壁纸切换（多显示器时统一设置为同一张填充壁纸）。"""

from __future__ import annotations

import os
from pathlib import Path

SPI_SETDESKWALLPAPER = 20
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDCHANGE = 0x02


def is_windows() -> bool:
    return os.name == "nt"


def set_wallpaper(image_path: Path | str) -> bool:
    """把 Windows 桌面壁纸设置为 image_path（填充模式）。非 Windows 会抛 RuntimeError。"""
    if not is_windows():
        raise RuntimeError("设置桌面壁纸仅支持 Windows；可用 --dry-run 预览。")
    path = str(Path(image_path).resolve())
    if not Path(path).exists():
        raise FileNotFoundError(path)

    import ctypes
    import winreg

    # 填充模式（Fill）：WallpaperStyle=10, TileWallpaper=0
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        r"Control Panel\Desktop",
        0,
        winreg.KEY_SET_VALUE,
    ) as key:
        winreg.SetValueEx(key, "WallpaperStyle", 0, winreg.REG_SZ, "10")
        winreg.SetValueEx(key, "TileWallpaper", 0, winreg.REG_SZ, "0")

    ok = ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER, 0, path, SPIF_UPDATEINIFILE | SPIF_SENDCHANGE
    )
    return bool(ok)