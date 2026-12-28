"""托盘常驻程序：启动时应用今日壁纸，跨天或配置变更时自动更新。"""

from __future__ import annotations

import os
import sys
import threading
import time
import webbrowser
from datetime import date, datetime, time as dt_time, timedelta
from pathlib import Path

from .packs import Pack, load_packs
from .planner import export_calendar_html, next_change_date
from .rules import Config, DayPlan, load_config, resolve_day
from .switcher import set_wallpaper

HEARTBEAT_SECONDS = 1800  # 最长休眠 30 分钟：平时零唤醒，同时兜底睡眠恢复 / 系统时间变化


def default_base_dir() -> Path:
    """打包成 exe 后使用 exe 所在目录，源码运行时使用当前工作目录。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path.cwd()


def apply_plan(plan: DayPlan, dry_run: bool = False) -> bool:
    """应用某个 DayPlan 的壁纸；返回是否真的调用了系统接口。"""
    if plan.wallpaper_path is None:
        raise RuntimeError(f"{plan.date} 没有可用的壁纸（检查 packs 与 rules.json）")
    if dry_run:
        print(f"[dry-run] {plan.date} → {plan.wallpaper_path}")
        return False
    ok = set_wallpaper(plan.wallpaper_path)
    if not ok:
        raise RuntimeError(f"系统拒绝设置壁纸：{plan.wallpaper_path}")
    return True


def _win_set_priority(priority_class: int) -> None:
    if os.name != "nt":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetPriorityClass(kernel32.GetCurrentProcess(), priority_class)
    except Exception:
        pass


def _win_lower_priority() -> None:
    """Windows 下把进程优先级降到 Below Normal，避免和前台程序抢 CPU。"""
    _win_set_priority(0x00004000)  # BELOW_NORMAL_PRIORITY_CLASS


def _win_trim_working_set() -> None:
    """进入游戏模式时尽量把不用的物理页还给系统（不改变提交内存）。"""
    if os.name != "nt":
        return
    try:
        import ctypes
        ctypes.windll.psapi.EmptyWorkingSet(ctypes.windll.kernel32.GetCurrentProcess())
    except Exception:
        pass


_single_instance_handle = None


def _acquire_single_instance() -> bool:
    """用命名互斥量保证只跑一个实例，避免重复常驻多占一份内存。"""
    global _single_instance_handle
    if os.name != "nt":
        return True
    try:
        import ctypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        handle = kernel32.CreateMutexW(None, False, "Local\\WallpaperCalendarSingleton")
        if not handle:
            return True
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            return False
        _single_instance_handle = handle
        return True
    except Exception:
        return True


def _open_path(path: Path) -> None:
    if sys.platform == "win32":
        import os
        os.startfile(str(path))  # type: ignore[attr-defined]
    else:
        webbrowser.open(path.resolve().as_uri())


def _make_icon_image():
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    paper = (245, 250, 255, 255)
    accent = (10, 132, 255, 255)
    draw.rounded_rectangle((5, 10, 59, 55), radius=9, fill=accent)
    draw.rectangle((5, 23, 59, 29), fill=paper)
    draw.rounded_rectangle((17, 6, 22, 16), radius=2, fill=paper)
    draw.rounded_rectangle((42, 6, 47, 16), radius=2, fill=paper)
    draw.rounded_rectangle((14, 35, 29, 48), radius=3, fill=paper)
    draw.rounded_rectangle((35, 35, 50, 48), radius=3, fill=paper)
    return img


def run_tray(config_path: Path, packs_dir: Path, base_dir: Path) -> None:
    """启动系统托盘程序（阻塞直到用户退出）。"""
    if not _acquire_single_instance():
        print("Wallpaper Calendar 已在运行，本次启动退出。", flush=True)
        return
    _win_lower_priority()
    try:
        import pystray
    except ImportError as exc:
        raise RuntimeError(
            "托盘模式需要 pystray 和 Pillow，请先执行：pip install -r requirements.txt"
        ) from exc

    config_path = Path(config_path)
    packs_dir = Path(packs_dir)
    base_dir = Path(base_dir)

    state: dict = {
        "config": load_config(config_path),
        "config_mtime": config_path.stat().st_mtime,
        "packs": load_packs(packs_dir),
        "current": None,
        "last_notified": None,
        "icon": None,
        "stop": threading.Event(),
        "wake": threading.Event(),
        "game_mode": False,
        "we_paused": False,
        "next_change": None,
        "next_change_for": None,
    }
    lock = threading.Lock()

    def notify(title: str, message: str) -> None:
        icon = state.get("icon")
        if icon is None:
            return
        try:
            icon.notify(message, title)
        except Exception:
            pass  # 某些托盘后端不支持气泡通知，忽略即可

    def apply_today(force: bool = False, announce: bool = False) -> DayPlan:
        with lock:
            cfg: Config = state["config"]
            packs: dict[str, Pack] = state["packs"]
            today = date.today()
            plan = resolve_day(cfg, packs, today)

            if plan.wallpaper_path is None:
                print(f"[warn] {today} 找不到可用壁纸，请检查 {packs_dir}", flush=True)
                return plan

            changed = state["current"] != plan.wallpaper_path
            if changed or force:
                try:
                    set_wallpaper(plan.wallpaper_path)
                    state["current"] = plan.wallpaper_path
                    print(f"[{time.strftime('%H:%M:%S')}] {today} → {plan.wallpaper_path}", flush=True)
                except Exception as exc:
                    print(f"[error] 设置壁纸失败：{exc}", flush=True)
                    return plan

            key = (today, plan.message)
            should_notify = bool(plan.message) and (
                announce
                or (changed and (plan.is_special or plan.trigger == "ambient"))
            )
            if should_notify and state["last_notified"] != key:
                notify(cfg.title, plan.message or "")
                state["last_notified"] = key
            return plan

    def reload_config() -> None:
        with lock:
            state["config"] = load_config(config_path)
            state["packs"] = load_packs(packs_dir)
            state["config_mtime"] = config_path.stat().st_mtime
            state["last_notified"] = None
            state["next_change"] = None
            state["next_change_for"] = None

    def wake_delay(now: datetime) -> float:
        """睡到下一个换壁纸日凌晨 00:00:05；没有更近的变化则最多睡 30 分钟。"""
        with lock:
            cfg: Config = state["config"]
            packs: dict[str, Pack] = state["packs"]
            today = now.date()
            if state["next_change_for"] != today:
                state["next_change"] = next_change_date(cfg, packs, today)
                state["next_change_for"] = today
            next_day = state["next_change"]
        target_date = next_day if next_day is not None else today + timedelta(days=1)
        target = datetime.combine(target_date, dt_time(0, 0, 5))
        delay = (target - now).total_seconds()
        if delay < 1.0:
            delay = 1.0
        return min(delay, float(HEARTBEAT_SECONDS))

    def scheduler() -> None:
        while not state["stop"].is_set():
            if state["game_mode"]:
                # 游戏模式：不应用壁纸、不发通知，只保留每小时一次的兜底唤醒
                state["wake"].wait(3600)
                state["wake"].clear()
                continue
            try:
                mtime = config_path.stat().st_mtime
                if mtime != state["config_mtime"]:
                    reload_config()
                apply_today()
            except Exception as exc:
                print(f"[error] {exc}", flush=True)
            try:
                delay = wake_delay(datetime.now())
            except Exception:
                delay = 60.0
            state["wake"].wait(delay)
            state["wake"].clear()

    def set_game_mode(enabled: bool) -> None:
        with lock:
            if state["game_mode"] == enabled:
                return
            state["game_mode"] = enabled
            title = state["config"].title
        if enabled:
            _win_set_priority(0x00000040)  # IDLE_PRIORITY_CLASS
            _win_trim_working_set()
            paused = False
            try:
                from .wallpaper_engine import detect_wallpaper_engine, run_control
                info = detect_wallpaper_engine(scan=False)
                if info.installed and info.running and info.exe is not None:
                    run_control(info.exe, "pause", timeout=5.0)
                    paused = True
            except Exception as exc:
                print(f"[warn] 暂停 Wallpaper Engine 失败：{exc}", flush=True)
            state["we_paused"] = paused
            print("[game] 游戏模式已开启", flush=True)
            notify(title, "游戏模式已开启：后台停止轮询，动态壁纸已暂停。" if paused else "游戏模式已开启：后台停止轮询与通知。")
        else:
            _win_lower_priority()
            if state.get("we_paused"):
                try:
                    from .wallpaper_engine import detect_wallpaper_engine, run_control
                    info = detect_wallpaper_engine(scan=False)
                    if info.installed and info.exe is not None:
                        run_control(info.exe, "play", timeout=5.0)
                except Exception as exc:
                    print(f"[warn] 恢复 Wallpaper Engine 失败：{exc}", flush=True)
                state["we_paused"] = False
            print("[game] 已退出游戏模式", flush=True)
            notify(title, "已退出游戏模式：后台调度恢复。")
        state["wake"].set()

    def on_toggle_game(icon, item) -> None:
        set_game_mode(not state["game_mode"])

    def on_apply(icon, item) -> None:
        try:
            plan = apply_today(force=True, announce=True)
            if plan.message:
                notify(state["config"].title, plan.message)
            else:
                notify(state["config"].title, f"已换上今日壁纸：{plan.label}")
        except Exception as exc:
            print(f"[error] {exc}", flush=True)

    def on_preview(icon, item) -> None:
        try:
            out = base_dir / f"壁纸日历-{date.today().year}.html"
            export_calendar_html(state["config"], state["packs"], date.today().year, out)
            _open_path(out)
        except Exception as exc:
            print(f"[error] 导出日历预览失败：{exc}", flush=True)

    def on_open_packs(icon, item) -> None:
        try:
            _open_path(packs_dir)
        except Exception as exc:
            print(f"[error] 打开目录失败：{exc}", flush=True)

    def on_reload(icon, item) -> None:
        try:
            reload_config()
            if state["game_mode"]:
                notify(state["config"].title, "配置已重新加载（游戏模式中，退出后生效）")
            else:
                apply_today(force=True, announce=False)
                notify(state["config"].title, "配置已重新加载")
        except Exception as exc:
            print(f"[error] 重新加载配置失败：{exc}", flush=True)
        state["wake"].set()

    def on_quit(icon, item) -> None:
        state["stop"].set()
        state["wake"].set()
        icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem("立即换壁纸", on_apply, default=True),
        pystray.MenuItem("游戏模式", on_toggle_game, checked=lambda item: bool(state.get("game_mode"))),
        pystray.MenuItem("查看年度日历预览", on_preview),
        pystray.MenuItem("打开壁纸包目录", on_open_packs),
        pystray.MenuItem("重新加载配置", on_reload),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("退出", on_quit),
    )
    icon = pystray.Icon("wallpaper-calendar", _make_icon_image(), state["config"].title, menu)
    state["icon"] = icon

    def setup(icon_obj) -> None:
        icon_obj.visible = True
        try:
            apply_today()
        except Exception as exc:
            print(f"[error] 启动应用壁纸失败：{exc}", flush=True)
        threading.Thread(target=scheduler, daemon=True).start()

    print(f"Wallpaper Calendar 已启动：配置 {config_path}，壁纸包 {packs_dir}", flush=True)
    icon.run(setup=setup)
    state["stop"].set()