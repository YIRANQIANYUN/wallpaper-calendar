"""Wallpaper Engine 探测与控制（Steam AppID 431960）。

只通过官方支持的方式与 Wallpaper Engine 交互：
1. 从 Steam 注册表 / libraryfolders.vdf 定位安装目录与 wallpaper32/64.exe
2. 扫描创意工坊与本机 projects 目录下的 project.json
3. 通过命令行 `-control openWallpaper -file ...` / `getWallpaper` 控制

本模块不修改 Wallpaper Engine 的任何文件，也不注入进程。
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

STEAM_APP_ID = "431960"
WE_EXE_NAMES = ("wallpaper64.exe", "wallpaper32.exe")
WE_PROCESS_NAMES = frozenset({
    "wallpaper64.exe",
    "wallpaper32.exe",
    "wallpaperui.exe",
    "webwallpaper64.exe",
    "webwallpaper32.exe",
})
_VDF_PATH_RE = re.compile(r'"path"\s+"((?:[^"\\]|\\.)*)"', re.IGNORECASE)
_ACF_INSTALLDIR_RE = re.compile(r'"installdir"\s+"([^"]+)"', re.IGNORECASE)


class WallpaperEngineError(RuntimeError):
    """Wallpaper Engine 控制失败。"""


@dataclass
class WeProject:
    id: str
    title: str
    type: str                       # scene | video | web | application | unknown
    directory: Path
    entry: Path                     # 传给 -file 的入口文件
    preview: Path | None = None
    source: str = "workshop"        # workshop | local
    tags: tuple[str, ...] = ()
    adult: bool = False             # 成人 / 限制级内容（contentrating、ratingsex 或关键词命中）


# 成人 / 限制级关键词：只匹配标题与标签（描述里的占位符 / 链接容易误伤），统一小写
_ADULT_KEYWORDS = (
    "r18", "r-18", "18+", "18禁", "nsfw", "hentai", "adult", "explicit",
    "nude", "naked", "porn", "ecchi", "eroge",
    "成人", "里番", "工口", "本子", "裸体", "色情", "福利姬", "黄油",
)


def is_adult_content(data: dict) -> bool:
    """判断 project.json / 工坊详情是否为成人（18+）内容。

    依据 Wallpaper Engine 官方分级字段：
    - contentrating: Everyone / Questionable / Mature（后两者默认过滤）
    - ratingsex: none / mild / full（mild 及以上默认过滤）
    再辅以标题 / 标签里的常见成人关键词兜底（不扫描述，避免命名示例等误伤）。
    """
    rating = str(data.get("contentrating") or "").strip().lower()
    if rating in ("mature", "questionable"):
        return True
    sex = str(data.get("ratingsex") or "").strip().lower()
    if sex in ("mild", "full"):
        return True
    parts = [str(data.get("title") or "")]
    tags = data.get("tags")
    if isinstance(tags, (list, tuple)):
        parts.extend(str(t.get("tag") if isinstance(t, dict) else t) for t in tags)
    elif isinstance(tags, str):
        parts.append(tags)
    text = " ".join(parts).lower()
    return any(k in text for k in _ADULT_KEYWORDS)


@dataclass
class WallpaperEngineInfo:
    installed: bool = False
    install_dir: Path | None = None
    exe: Path | None = None
    workshop_dirs: list[Path] = field(default_factory=list)
    projects: list[WeProject] = field(default_factory=list)
    running: bool = False


# --------------------------------------------------------------------------
# Steam / Wallpaper Engine 安装位置探测
# --------------------------------------------------------------------------

def _registry_steam_roots() -> list[Path]:
    if os.name != "nt":
        return []
    roots: list[Path] = []
    try:
        import winreg
    except ImportError:
        return roots

    keys = [
        (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
    ]
    for hive, subkey, value_name in keys:
        try:
            with winreg.OpenKey(hive, subkey) as key:
                value, _ = winreg.QueryValueEx(key, value_name)
            if value:
                path = Path(str(value))
                if path not in roots:
                    roots.append(path)
        except OSError:
            continue
    return roots


def find_steam_roots(
    *,
    use_registry: bool = True,
    extra_roots: Sequence[Path | str] | None = None,
) -> list[Path]:
    roots: list[Path] = []
    if use_registry:
        roots.extend(_registry_steam_roots())
    for extra in extra_roots or []:
        path = Path(extra)
        if path not in roots:
            roots.append(path)
    return roots


def parse_library_folders(vdf_path: Path | str) -> list[Path]:
    """解析 steamapps/libraryfolders.vdf，返回所有 Steam 库根目录。"""
    vdf_path = Path(vdf_path)
    if not vdf_path.exists():
        return []
    try:
        text = vdf_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    paths: list[Path] = []
    for match in _VDF_PATH_RE.finditer(text):
        raw = match.group(1).replace("\\\\", "\\")
        if not raw:
            continue
        path = Path(raw)
        if path not in paths:
            paths.append(path)
    return paths


def _library_folders(libraries: Sequence[Path]) -> list[Path]:
    result: list[Path] = []
    for library in libraries:
        for candidate in [Path(library), *parse_library_folders(Path(library) / "steamapps" / "libraryfolders.vdf")]:
            if candidate not in result:
                result.append(candidate)
    return result


def _find_install(libraries: Sequence[Path]) -> tuple[Path | None, Path | None]:
    for library in libraries:
        steamapps = library / "steamapps"
        candidates: list[Path] = []

        manifest = steamapps / f"appmanifest_{STEAM_APP_ID}.acf"
        if manifest.exists():
            try:
                text = manifest.read_text(encoding="utf-8", errors="ignore")
                match = _ACF_INSTALLDIR_RE.search(text)
                if match:
                    candidates.append(steamapps / "common" / match.group(1))
            except OSError:
                pass
        candidates.append(steamapps / "common" / "wallpaper_engine")

        for folder in candidates:
            if not folder.exists():
                continue
            for exe_name in WE_EXE_NAMES:
                exe = folder / exe_name
                if exe.exists():
                    return folder, exe
    return None, None


def find_workshop_dirs(libraries: Sequence[Path]) -> list[Path]:
    dirs: list[Path] = []
    for library in libraries:
        directory = library / "steamapps" / "workshop" / "content" / STEAM_APP_ID
        if directory.exists() and directory not in dirs:
            dirs.append(directory)
    return dirs


# --------------------------------------------------------------------------
# 壁纸项目扫描
# --------------------------------------------------------------------------

def scan_projects(directories: Iterable[Path | str], source: str = "workshop") -> list[WeProject]:
    """扫描目录下所有含 project.json 的壁纸项目。"""
    projects: list[WeProject] = []
    seen: set[Path] = set()
    for base in directories:
        base = Path(base)
        if not base.exists():
            continue
        for manifest in sorted(base.rglob("project.json")):
            project_dir = manifest.parent
            if project_dir in seen:
                continue
            seen.add(project_dir)
            try:
                data = json.loads(manifest.read_text(encoding="utf-8", errors="ignore"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(data, dict):
                continue

            project_type = str(data.get("type") or "unknown").lower()
            entry: Path | None = None
            file_field = data.get("file")
            if project_type == "scene":
                # 官方 CLI 文档：Scene 类型指向 project.json
                entry = manifest
            elif file_field:
                candidate = project_dir / str(file_field)
                if candidate.exists():
                    entry = candidate
            if entry is None:
                for fallback in ("index.html",):
                    candidate = project_dir / fallback
                    if candidate.exists():
                        entry = candidate
                        break
            if entry is None:
                entry = manifest

            preview: Path | None = None
            if data.get("preview"):
                candidate = project_dir / str(data["preview"])
                if candidate.exists():
                    preview = candidate

            raw_tags = data.get("tags")
            if isinstance(raw_tags, (list, tuple)):
                tags = tuple(str(tag).strip() for tag in raw_tags if str(tag).strip())
            elif isinstance(raw_tags, str) and raw_tags.strip():
                tags = (raw_tags.strip(),)
            else:
                tags = ()

            projects.append(WeProject(
                id=project_dir.name,
                title=str(data.get("title") or project_dir.name),
                type=project_type,
                directory=project_dir,
                entry=entry,
                preview=preview,
                source=source,
                tags=tags,
                adult=is_adult_content(data),
            ))
    return projects


# --------------------------------------------------------------------------
# 运行状态探测
# --------------------------------------------------------------------------

def list_processes() -> dict[int, str]:
    """返回 {pid: 进程名小写}。仅 Windows 实现，其他平台返回空字典。"""
    if os.name != "nt":
        return {}
    import ctypes
    from ctypes import wintypes

    TH32CS_SNAPPROCESS = 0x00000002

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_void_p),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", wintypes.WCHAR * 260),
        ]

    kernel32 = ctypes.windll.kernel32
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snapshot or snapshot == wintypes.HANDLE(-1).value:
        return {}

    processes: dict[int, str] = {}
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
        while ok:
            processes[int(entry.th32ProcessID)] = str(entry.szExeFile).lower()
            ok = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snapshot)
    return processes


def list_process_names() -> set[str]:
    """返回当前进程名集合（小写）。"""
    return set(list_processes().values())


def is_wallpaper_engine_running(process_names: Iterable[str] | None = None) -> bool:
    names = {
        str(name).lower()
        for name in (process_names if process_names is not None else list_process_names())
    }
    return bool(names & WE_PROCESS_NAMES)


def find_wallpaper_engine_windows() -> list[tuple[int, int]]:
    """返回 Wallpaper Engine 可见顶层窗口的 [(hwnd, pid)]，用于贴合跟随。

    主界面通常是 wallpaperui.exe；找不到时退化到 wallpaper64.exe / wallpaper32.exe。
    仅 Windows 实现，其他平台返回空列表。
    """
    if os.name != "nt":
        return []
    processes = list_processes()
    ui_pids = {pid for pid, name in processes.items() if name == "wallpaperui.exe"}
    if not ui_pids:
        ui_pids = {pid for pid, name in processes.items() if name in WE_EXE_NAMES}
    if not ui_pids:
        return []

    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    found: list[tuple[int, int]] = []
    try:
        user32.GetWindowThreadProcessId.argtypes = [
            wintypes.HWND, ctypes.POINTER(wintypes.DWORD)
        ]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        user32.IsWindowVisible.argtypes = [wintypes.HWND]
        user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]

        def callback(hwnd, _lparam):
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if (
                pid.value in ui_pids
                and user32.IsWindowVisible(hwnd)
                and user32.GetWindowTextLengthW(hwnd) > 0
            ):
                try:
                    handle = int(hwnd)
                except TypeError:
                    handle = int(ctypes.cast(hwnd, ctypes.c_void_p).value or 0)
                if handle:
                    found.append((handle, int(pid.value)))
            return True

        user32.EnumWindows(enum_proc(callback), 0)
    except Exception:
        return []
    return found


# --------------------------------------------------------------------------
# 总探测入口
# --------------------------------------------------------------------------

def detect_wallpaper_engine(
    *,
    steam_roots: Sequence[Path | str] | None = None,
    extra_roots: Sequence[Path | str] | None = None,
    use_registry: bool = True,
    process_names: Iterable[str] | None = None,
    scan: bool = True,
) -> WallpaperEngineInfo:
    """探测 Wallpaper Engine 的安装、运行状态与壁纸项目。"""
    if steam_roots is not None:
        roots = [Path(root) for root in steam_roots]
    else:
        roots = find_steam_roots(use_registry=use_registry, extra_roots=extra_roots)

    libraries = _library_folders(roots)
    install_dir, exe = _find_install(libraries)
    workshop_dirs = find_workshop_dirs(libraries)

    info = WallpaperEngineInfo(
        installed=install_dir is not None,
        install_dir=install_dir,
        exe=exe,
        workshop_dirs=workshop_dirs,
        running=is_wallpaper_engine_running(process_names),
    )
    if scan and install_dir is not None:
        local_projects = install_dir / "projects"
        local_dirs = [local_projects] if local_projects.exists() else []
        info.projects = scan_projects(workshop_dirs, "workshop") + scan_projects(local_dirs, "local")
    return info


# --------------------------------------------------------------------------
# 命令行控制（官方 CLI）
# --------------------------------------------------------------------------

def _creation_flags() -> int:
    # Windows: CREATE_NO_WINDOW，避免弹出控制台窗口
    return 0x08000000 if os.name == "nt" else 0


def build_control_command(exe: Path | str, control: str, *args: object) -> list[str]:
    return [str(exe), "-control", str(control), *[str(arg) for arg in args]]


def build_open_wallpaper_command(
    exe: Path | str,
    entry: Path | str,
    *,
    monitor: int | None = None,
    location: str | None = None,
    preset: str | None = None,
) -> list[str]:
    command = build_control_command(exe, "openWallpaper", "-file", str(entry))
    if monitor is not None:
        command += ["-monitor", str(monitor)]
    if location:
        command += ["-location", str(location)]
    if preset:
        command += ["-preset", str(preset)]
    return command


def run_control(
    exe: Path | str,
    control: str,
    *args: object,
    timeout: float = 10.0,
    dry_run: bool = False,
) -> subprocess.CompletedProcess:
    command = build_control_command(exe, control, *args)
    if dry_run:
        return subprocess.CompletedProcess(command, 0, "", "")
    try:
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=_creation_flags(),
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise WallpaperEngineError(f"调用 Wallpaper Engine CLI 失败：{exc}") from exc


def open_wallpaper(
    info: WallpaperEngineInfo,
    project: WeProject | Path | str,
    *,
    monitor: int | None = None,
    location: str | None = None,
    timeout: float = 10.0,
    dry_run: bool = False,
) -> subprocess.CompletedProcess:
    """让正在运行的 Wallpaper Engine 切换壁纸。"""
    if info.exe is None:
        raise WallpaperEngineError("未找到 wallpaper32.exe / wallpaper64.exe")
    if not info.running and not dry_run:
        raise WallpaperEngineError("Wallpaper Engine 未运行，请先打开 Wallpaper Engine")
    entry = project.entry if isinstance(project, WeProject) else Path(project)
    if not str(entry).strip():
        raise WallpaperEngineError("壁纸路径为空，已取消切换（不会清空当前桌面壁纸）")
    command = build_open_wallpaper_command(
        info.exe, entry, monitor=monitor, location=location,
    )
    if dry_run:
        return subprocess.CompletedProcess(command, 0, "", "")
    try:
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=_creation_flags(),
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise WallpaperEngineError(f"调用 Wallpaper Engine CLI 失败：{exc}") from exc


def get_current_wallpaper(
    exe: Path | str,
    *,
    monitor: int | None = None,
    timeout: float = 5.0,
    dry_run: bool = False,
) -> str:
    """查询 Wallpaper Engine 当前主壁纸路径（getWallpaper 输出到 stdout）。"""
    args: list[object] = []
    if monitor is not None:
        args += ["-monitor", str(monitor)]
    result = run_control(exe, "getWallpaper", *args, timeout=timeout, dry_run=dry_run)
    if dry_run:
        return " ".join(result.args) if isinstance(result.args, list) else ""
    return (result.stdout or "").strip()


def _repair_selected_path(file_value: str) -> str:
    """修复 WE config 里偶发的中文文件名乱码路径（只修返回值，不改 WE 配置）。

    路径不存在时，在同目录里按扩展名找唯一候选文件；找不到再尝试常见编码回转。
    """
    try:
        p = Path(file_value)
        if p.exists():
            return file_value
        parent = p.parent
        if parent.is_dir():
            ext = p.suffix.lower()
            cands = [f for f in parent.iterdir() if f.is_file() and f.suffix.lower() == ext]
            if len(cands) == 1:
                return str(cands[0])
        for enc in ("gbk", "big5", "shift_jis"):
            try:
                fixed = file_value.encode("cp1252", errors="ignore").decode(enc, errors="ignore")
            except (UnicodeEncodeError, UnicodeDecodeError):
                continue
            if fixed and fixed != file_value and Path(fixed).exists():
                return fixed
    except OSError:
        pass
    return file_value


def read_selected_wallpapers(install_dir: Path | str) -> dict[str, str]:
    """从 Wallpaper Engine 的 config.json 读取每个显示器当前正在使用的文件。

    WE 2.9 的 getWallpaper 命令行在部分机器上标准输出为空，因此用主题配置里的
    `general.wallpaperconfig.selectedwallpapers` 作为可靠回读来源。
    返回 {"Monitor0": "D:/.../scene.pkg", ...}。
    """
    config_path = Path(install_dir) / "config.json"
    if not config_path.is_file():
        return {}
    try:
        data = json.loads(config_path.read_text(encoding="utf-8", errors="ignore"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    users = [v for k, v in data.items() if not str(k).startswith("?") and isinstance(v, dict)]
    for user in users:
        general = user.get("general")
        if not isinstance(general, dict):
            continue
        wc = general.get("wallpaperconfig")
        if not isinstance(wc, dict):
            continue
        selected = wc.get("selectedwallpapers")
        if not isinstance(selected, dict):
            continue
        out: dict[str, str] = {}
        for mon, rec in selected.items():
            if isinstance(rec, dict):
                file_value = rec.get("file")
                if file_value:
                    out[str(mon)] = _repair_selected_path(str(file_value))
        return out
    return {}


def current_wallpaper_path(info: WallpaperEngineInfo, monitor: int = 0) -> str:
    """读取指定显示器当前壁纸路径：先尝试官方 CLI，再回退读 config.json。"""
    if info.exe is not None and info.running:
        try:
            out = get_current_wallpaper(info.exe, monitor=monitor, timeout=2.5)
        except WallpaperEngineError:
            out = ""
        if out:
            return _repair_selected_path(out)
    if info.install_dir is not None:
        selected = read_selected_wallpapers(info.install_dir)
        return selected.get(f"Monitor{monitor}", "")
    return ""


def _norm_path_text(path: Path | str) -> str:
    try:
        return os.path.normcase(os.path.normpath(str(Path(path).resolve())))
    except OSError:
        return os.path.normcase(os.path.normpath(str(path))).replace("\\", "/")


def entry_matches_active(entry: Path | str, active: Path | str) -> bool:
    """判断 WE 当前壁纸路径是否就是刚请求的壁纸。

    场景壁纸传入 project.json，而 WE 配置里记的是同目录下的 scene.pkg；
    视频/网页壁纸一般记录实际入口文件。因此同时比较完整路径与项目目录。
    """
    if not active:
        return False
    target = Path(entry)
    cur = Path(active)
    if _norm_path_text(target) == _norm_path_text(cur):
        return True
    # 场景壁纸传入 project.json，WE 配置记录的是同目录里的 scene.pkg；
    # 视频 / 网页 / 用户上传视频必须精确匹配文件，不能只看目录（避免误判同目录的其他文件）。
    if target.name.lower() != "project.json":
        return False
    try:
        return _norm_path_text(target.parent) == _norm_path_text(cur.parent)
    except OSError:
        return False


def wait_for_wallpaper_applied(
    info: WallpaperEngineInfo,
    entry: Path | str,
    *,
    monitor: int = 0,
    timeout: float = 4.0,
    poll: float = 0.25,
) -> tuple[bool, str]:
    """轮询确认 Wallpaper Engine 是否已经把目标壁纸设到指定显示器。"""
    deadline = time.monotonic() + max(0.4, timeout)
    last = ""
    while True:
        last = current_wallpaper_path(info, monitor=monitor)
        if entry_matches_active(entry, last):
            return True, last
        if time.monotonic() >= deadline:
            return False, last
        time.sleep(poll)


def ensure_running(
    info: WallpaperEngineInfo,
    *,
    timeout: float = 8.0,
) -> bool:
    """若 WE 未运行，尝试启动它并等待主进程上线。"""
    if info.running:
        return True
    if info.exe is None:
        return False
    try:
        if os.name == "nt":
            os.startfile(str(info.exe))  # type: ignore[attr-defined]
        else:
            subprocess.Popen([str(info.exe)])
    except OSError:
        return False
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if is_wallpaper_engine_running():
            info.running = True
            return True
        time.sleep(0.35)
    return False


def apply_project(
    info: WallpaperEngineInfo,
    project: WeProject | Path | str,
    *,
    monitor: int = 0,
    timeout: float = 10.0,
    verify_timeout: float = 4.0,
) -> tuple[bool, str]:
    """真正让 Wallpaper Engine 应用一张壁纸（场景 / 视频 / 网页）。

    返回 (是否成功, 详细说明/当前壁纸路径)。
    - 不会回退到 Windows 静态壁纸 API，避免拿封面图冒充壁纸。
    - 调用前确认/启动 WE，调用后从 CLI 标准输出或 config.json 回读确认。
    - 切换失败时尽力恢复切换前的壁纸，绝不让桌面变黑 / 被清空。
    """
    entry = project.entry if isinstance(project, WeProject) else Path(project)
    if info.exe is None:
        return False, "未找到 Wallpaper Engine（Steam AppID 431960），请确认已安装"
    if not str(entry) or not entry.exists():
        return False, f"壁纸入口文件不存在：{entry}"
    if not ensure_running(info):
        return False, "Wallpaper Engine 未运行，请先打开 Wallpaper Engine"
    # 切换前先记下当前壁纸，失败时恢复，避免 WE 关掉旧壁纸后新壁纸没起来导致黑屏
    prev = ""
    try:
        prev = current_wallpaper_path(info, monitor=monitor)
    except Exception:
        prev = ""
    try:
        result = open_wallpaper(info, project, monitor=monitor, timeout=timeout)
    except WallpaperEngineError as exc:
        return False, str(exc)
    if result.returncode != 0:
        err = (result.stderr or result.stdout or "").strip()
        detail = f"Wallpaper Engine 拒绝切换（退出码 {result.returncode}）{('：' + err) if err else ''}"
        return False, detail + _restore_previous(info, prev, entry, monitor)
    ok, active = wait_for_wallpaper_applied(info, entry, monitor=monitor, timeout=verify_timeout)
    if ok:
        return True, active
    detail = f"Wallpaper Engine 未确认切换成功（当前：{active or '未知'}）"
    return False, detail + _restore_previous(info, prev, entry, monitor)


def _restore_previous(
    info: WallpaperEngineInfo,
    prev: str,
    entry: Path,
    monitor: int,
) -> str:
    """切换失败后尽力把原壁纸换回去；返回追加到错误说明里的后缀。"""
    if not prev:
        return ""
    try:
        if entry_matches_active(entry, prev):
            return ""
        if not Path(prev).exists():
            return ""
        open_wallpaper(info, prev, monitor=monitor, timeout=6.0)
        return "；已恢复原壁纸"
    except Exception:
        return ""


def workshop_page_url(workshop_id: str) -> str:
    return f"https://steamcommunity.com/sharedfiles/filedetails/?id={workshop_id}"


def steam_subscribe_url(workshop_id: str) -> str:
    """用 Steam 客户端协议打开工坊详情页，方便用户点订阅。"""
    return f"steam://url/CommunityFilePage/{workshop_id}"