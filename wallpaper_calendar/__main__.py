"""命令行入口：python -m wallpaper_calendar"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from . import __version__
from .app import apply_plan, default_base_dir, run_tray
from .packs import PackError, load_packs
from .planner import build_year_plan, export_calendar_html, iter_changes
from .rules import ConfigError, load_config, resolve_day


def _resolve_paths(args) -> tuple[Path, Path, Path]:
    base_dir = default_base_dir()
    config_path = Path(args.config) if args.config else base_dir / "rules.json"
    packs_dir = Path(args.packs) if args.packs else base_dir / "packs"
    return config_path, packs_dir, base_dir


def _cmd_plan(args, config, packs) -> int:
    year = args.plan
    plans = build_year_plan(config, packs, year)
    changes = list(iter_changes(plans))
    print(f"{year} 年度壁纸计划 · {len(changes)} 次轮换（含特殊日与区间切换）\n")
    print(f"{'日期':<12}{'星期':<6}{'触发':<8}{'壁纸包':<14}{'壁纸':<18}备注")
    print("-" * 78)
    for plan, _prev in changes:
        d = plan.date
        note_parts = []
        if plan.label and plan.label != plan.pack:
            note_parts.append(plan.label)
        if plan.message:
            note_parts.append(plan.message)
        print(
            f"{d.isoformat():<12}{plan.weekday_cn:<6}{plan.trigger:<8}"
            f"{plan.pack:<14}{(plan.wallpaper or '-'):<18}{' · '.join(note_parts)}"
        )
    specials = sum(1 for p in plans if p.is_special)
    print(f"\n合计：{len(changes)} 次轮换，其中特殊日 {specials} 天。")
    return 0


def _cmd_export(args, config, packs, base_dir: Path) -> int:
    year = args.export_calendar
    output = Path(args.output) if args.output else base_dir / f"壁纸日历-{year}.html"
    written = export_calendar_html(config, packs, year, output)
    print(f"已导出年度日历预览：{written.resolve()}")
    return 0


def _cmd_once(args, config, packs) -> int:
    target = date.fromisoformat(args.date) if args.date else date.today()
    plan = resolve_day(config, packs, target)
    print(f"{plan.date} {plan.weekday_cn} · {plan.lunar_text}" + (f" · {plan.term}" if plan.term else ""))
    print(f"触发：{plan.trigger} · 规则：{plan.rule_name or '—'} · 壁纸包：{plan.pack}")
    print(f"壁纸：{plan.wallpaper_path or '（无可用壁纸）'}")
    if plan.message:
        print(f"提示：{plan.message}")
    if args.dry_run:
        apply_plan(plan, dry_run=True)
        return 0
    try:
        apply_plan(plan, dry_run=False)
    except RuntimeError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    print("已设置为桌面壁纸。")
    return 0


def _cmd_detect_we(args) -> int:
    from .classify import CATEGORIES, UNCATEGORIZED_ID, UNCATEGORIZED_TITLE, group_projects
    from .wallpaper_engine import detect_wallpaper_engine

    extra = [args.steam_dir] if getattr(args, "steam_dir", None) else None
    info = detect_wallpaper_engine(extra_roots=extra)
    if not info.installed:
        print("未检测到 Wallpaper Engine（Steam AppID 431960）。")
        print("如果 Steam 装在非默认库，可用 --steam-dir 指定 Steam 根目录后重试。")
        return 1
    print("已检测到 Wallpaper Engine")
    print(f"  安装目录：{info.install_dir}")
    print(f"  CLI 程序：{info.exe}")
    print(f"  运行状态：{'运行中' if info.running else '未运行（切换前需先启动）'}")
    print(f"  工坊目录：{', '.join(str(p) for p in info.workshop_dirs) or '（无）'}")

    buckets = group_projects(info.projects)
    auto_count = sum(
        len(items) for category_id, items in buckets.items()
        if category_id != UNCATEGORIZED_ID
    )
    uncategorized = buckets[UNCATEGORIZED_ID]
    print(f"  已扫描壁纸项目：{len(info.projects)} 个（自动归类 {auto_count} 个，未归类 {len(uncategorized)} 个）")

    def print_items(items) -> None:
        for project in items[:8]:
            tag_text = f" · 标签 {', '.join(project.tags[:4])}" if project.tags else ""
            print(f"    - [{project.type}] {project.title}{tag_text}")
        if len(items) > 8:
            print(f"    … 其余 {len(items) - 8} 个已省略")

    for category in CATEGORIES:
        items = buckets[category.id]
        if not items:
            continue
        print(f"\n  [{category.title}] {len(items)} 个 · {category.description}")
        print_items(items)

    if uncategorized:
        print(f"\n  [{UNCATEGORIZED_TITLE} · 需要你自行选择] {len(uncategorized)} 个")
        print_items(uncategorized)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wallpaper-calendar",
        description="到什么日子，换什么壁纸。按节日、农历、节气、纪念日自动切换桌面壁纸。",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--config", help="rules.json 路径（默认：当前目录/程序目录）")
    parser.add_argument("--packs", help="壁纸包目录（默认：当前目录/程序目录下的 packs）")
    parser.add_argument("--once", action="store_true", help="按今天的计划换一次壁纸后退出")
    parser.add_argument("--date", help="配合 --once 模拟指定日期，格式 YYYY-MM-DD")
    parser.add_argument("--dry-run", action="store_true", help="只打印结果，不真正设置壁纸")
    parser.add_argument("--plan", type=int, metavar="YEAR", help="打印某年的壁纸轮换计划")
    parser.add_argument("--export-calendar", type=int, metavar="YEAR", help="导出某年的年度壁纸日历 HTML")
    parser.add_argument("--output", help="配合 --export-calendar 指定输出路径")
    parser.add_argument(
        "--detect-we", action="store_true",
        help="检测 Wallpaper Engine 安装目录、运行状态与创意工坊壁纸项目",
    )
    parser.add_argument("--steam-dir", help="配合 --detect-we 指定 Steam 根目录（非默认库时使用）")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config_path, packs_dir, base_dir = _resolve_paths(args)

    if args.detect_we:
        return _cmd_detect_we(args)

    try:
        config = load_config(config_path)
        packs = load_packs(packs_dir)
    except (ConfigError, PackError) as exc:
        print(f"配置错误：{exc}", file=sys.stderr)
        return 1

    if not packs:
        print(f"未找到任何壁纸包：{packs_dir}", file=sys.stderr)
        return 1

    if args.plan is not None:
        return _cmd_plan(args, config, packs)
    if args.export_calendar is not None:
        return _cmd_export(args, config, packs, base_dir)
    if args.once:
        try:
            return _cmd_once(args, config, packs)
        except ValueError as exc:
            print(f"日期格式错误：{exc}（应为 YYYY-MM-DD）", file=sys.stderr)
            return 1

    if sys.platform != "win32":
        print(
            "托盘模式仅支持 Windows。当前系统可用：\n"
            "  python -m wallpaper_calendar --once --dry-run\n"
            "  python -m wallpaper_calendar --plan 2027\n"
            "  python -m wallpaper_calendar --export-calendar 2027",
            file=sys.stderr,
        )
        return 1

    try:
        run_tray(config_path, packs_dir, base_dir)
    except RuntimeError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BrokenPipeError:
        # 例如 `python -m wallpaper_calendar --plan 2027 | head` 提前关闭管道
        try:
            sys.stdout.close()
        finally:
            raise SystemExit(0)