"""年度计划生成与可分享的年度日历 HTML 导出。"""

from __future__ import annotations

import calendar
import html
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable

from .demo_shell import APP_CSS, EGG_HTML, SHELL_CHILD_JS, topbar_html
from .packs import Pack
from .rules import Config, DayPlan, resolve_day

MONTH_CN = [
    "一月", "二月", "三月", "四月", "五月", "六月",
    "七月", "八月", "九月", "十月", "十一月", "十二月",
]
MONTH_EN = [
    "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
]
WEEK_HEAD = ["一", "二", "三", "四", "五", "六", "日"]

# 没有在 manifest 中指定 color 时按顺序取色（暖纸色系，避开蓝紫）
PALETTE = [
    "#5F7F5A", "#C07A3E", "#B5523B", "#4F7186", "#9A8454",
    "#A85A63", "#4C8279", "#A38C4A", "#6B7468", "#9C6B4F",
]


def build_year_plan(config: Config, packs: dict[str, Pack], year: int) -> list[DayPlan]:
    """返回 year 年 1 月 1 日到 12 月 31 日的逐日计划。"""
    plans: list[DayPlan] = []
    d = date(year, 1, 1)
    while d.year == year:
        plans.append(resolve_day(config, packs, d))
        d = date.fromordinal(d.toordinal() + 1)
    return plans


def _wallpaper_key(plan: DayPlan):
    return (plan.pack, str(plan.wallpaper_path) if plan.wallpaper_path else plan.wallpaper)


def iter_changes(plans: list[DayPlan]) -> Iterable[tuple[DayPlan, DayPlan | None]]:
    """逐日比较，返回壁纸发生变化的日期及前一天计划（第一天也算一次）。"""
    prev: DayPlan | None = None
    for plan in plans:
        if prev is None or _wallpaper_key(prev) != _wallpaper_key(plan):
            yield plan, prev
        prev = plan


def count_rotations(plans: list[DayPlan]) -> int:
    return sum(1 for _ in iter_changes(plans))


def next_change_date(
    config: Config,
    packs: dict[str, Pack],
    start: date,
    horizon_days: int = 370,
) -> date | None:
    """从 start 往后找第一个「壁纸或当天提示会变化」的日期，用于事件驱动调度。

    即使节日当天沿用同一张图（例如圣诞季区间图恰好等于圣诞当天图），
    只要通知文案变了也算变化，保证节日当天仍会被唤醒并弹出提醒。
    """
    base_plan = resolve_day(config, packs, start)
    base_key = (base_plan.wallpaper_path, base_plan.message or "")
    for offset in range(1, horizon_days + 1):
        candidate = start + timedelta(days=offset)
        plan = resolve_day(config, packs, candidate)
        if (plan.wallpaper_path, plan.message or "") != base_key:
            return candidate
    return None


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    color = color.strip().lstrip("#")
    if len(color) == 3:
        color = "".join(c * 2 for c in color)
    if len(color) != 6:
        return (138, 133, 120)
    try:
        return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError:
        return (138, 133, 120)


def _rgba(color: str, alpha: float) -> str:
    r, g, b = _hex_to_rgb(color)
    return f"rgba({r}, {g}, {b}, {alpha})"


def _pack_colors(packs: dict[str, Pack]) -> dict[str, str]:
    colors: dict[str, str] = {}
    for index, (pack_id, pack) in enumerate(sorted(packs.items())):
        fallback = PALETTE[index % len(PALETTE)]
        if pack.color and len(pack.color.strip().lstrip("#")) in (3, 6):
            colors[pack_id] = pack.color
        else:
            colors[pack_id] = fallback
    return colors


CSS = """
:root {
  --paper: #F7F2E8;
  --paper-deep: #EFE8DA;
  --ink: #2B2622;
  --muted: #7C7267;
  --line: rgba(43, 38, 34, 0.10);
  --accent: #B5482F;
  --card: #FFFCF7;
}
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body {
  background: var(--paper);
  color: var(--ink);
  font-family: "Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei", "Hiragino Sans GB", sans-serif;
  -webkit-font-smoothing: antialiased;
  background-image:
    radial-gradient(circle at 12% 8%, rgba(192, 122, 62, 0.10), transparent 34%),
    radial-gradient(circle at 88% 0%, rgba(76, 130, 121, 0.10), transparent 36%);
}
.page { max-width: 1180px; margin: 0 auto; padding: 46px 40px 40px; }
.hero {
  display: flex; justify-content: space-between; align-items: flex-end; gap: 32px;
  padding-bottom: 28px; border-bottom: 1px solid var(--line); margin-bottom: 26px;
}
.kicker {
  margin: 0 0 14px; font-size: 12px; letter-spacing: 0.28em; color: var(--muted);
  text-transform: uppercase;
}
.hero h1 {
  margin: 0; font-family: "Noto Serif CJK SC", "Songti SC", "STSong", serif;
  font-weight: 700; font-size: 76px; line-height: 0.98; letter-spacing: 0.01em;
}
.hero h1 span { display: inline-block; margin-top: 14px; font-size: 30px; letter-spacing: 0.12em; }
.lead { margin: 18px 0 0; font-size: 16px; color: var(--muted); letter-spacing: 0.06em; }
.stats { display: flex; gap: 14px; flex-wrap: wrap; justify-content: flex-end; }
.stat {
  min-width: 112px; padding: 16px 18px 14px; background: var(--card);
  border: 1px solid var(--line); border-radius: 14px;
  box-shadow: 0 6px 18px rgba(43, 38, 34, 0.04);
}
.stat b {
  display: block; font-family: "Noto Serif CJK SC", "Songti SC", serif;
  font-size: 34px; line-height: 1; color: var(--accent);
}
.stat span { display: block; margin-top: 8px; font-size: 12px; color: var(--muted); letter-spacing: 0.05em; }
.legend { display: flex; flex-wrap: wrap; gap: 10px 18px; margin: 0 0 26px; padding: 0; list-style: none; }
.legend li { display: inline-flex; align-items: center; gap: 8px; font-size: 13px; color: #554D44; }
.legend i { width: 12px; height: 12px; border-radius: 4px; display: inline-block; }
.legend em { font-style: normal; color: var(--muted); font-size: 12px; }
.months { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; }
.month {
  background: var(--card); border: 1px solid var(--line); border-radius: 18px;
  padding: 18px 16px 16px; box-shadow: 0 8px 24px rgba(43, 38, 34, 0.04);
  break-inside: avoid;
}
.month-head { display: flex; align-items: baseline; justify-content: space-between; margin: 0 4px 12px; }
.month-head h2 {
  margin: 0; font-family: "Noto Serif CJK SC", "Songti SC", serif;
  font-size: 21px; font-weight: 700; letter-spacing: 0.08em;
}
.month-head small { font-size: 11px; letter-spacing: 0.22em; color: var(--muted); }
.weekdays, .days { display: grid; grid-template-columns: repeat(7, 1fr); gap: 5px; }
.weekdays { margin-bottom: 6px; }
.weekdays span { text-align: center; font-size: 11px; color: var(--muted); padding: 2px 0; }
.day {
  position: relative; min-height: 52px; border-radius: 10px; padding: 6px 6px 5px;
  background: #F4EFE5; display: flex; flex-direction: column; justify-content: space-between;
  overflow: hidden;
}
.day.empty { background: transparent; }
.day .num { font-size: 14px; font-weight: 600; line-height: 1; }
.day .lunar { font-size: 9px; color: rgba(43, 38, 34, 0.52); line-height: 1.1; white-space: nowrap; }
.day.special { box-shadow: inset 0 0 0 1.5px var(--dot); }
.day.special .num { color: var(--dot); }
.day .dot {
  position: absolute; top: 6px; right: 6px; width: 6px; height: 6px; border-radius: 50%;
  background: var(--dot);
}
.day .tag {
  position: absolute; left: 5px; bottom: 4px; max-width: calc(100% - 10px);
  font-size: 9px; line-height: 1.2; padding: 1px 4px; border-radius: 4px;
  color: #FFFDF8; background: var(--dot); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.day.special .lunar { opacity: 0; }
.highlights { margin-top: 30px; padding-top: 24px; border-top: 1px solid var(--line); }
.highlights h2 {
  margin: 0 0 14px; font-family: "Noto Serif CJK SC", "Songti SC", serif;
  font-size: 22px; letter-spacing: 0.08em;
}
.highlights ul {
  list-style: none; padding: 0; margin: 0;
  display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px 26px;
}
.highlights li {
  display: flex; align-items: baseline; gap: 10px; padding: 8px 0;
  border-bottom: 1px dashed var(--line); font-size: 13px;
}
.highlights time {
  font-family: "Noto Serif CJK SC", "Songti SC", serif; font-weight: 700;
  font-size: 15px; color: var(--accent); min-width: 46px;
}
.highlights b { font-weight: 600; white-space: nowrap; }
.highlights span.msg { color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
footer {
  margin-top: 30px; padding-top: 16px; border-top: 1px solid var(--line);
  display: flex; justify-content: space-between; color: var(--muted); font-size: 12px; letter-spacing: 0.06em;
}
@media print {
  body { background: #FFF; }
  .page { max-width: none; padding: 18px; }
  .month, .stat { box-shadow: none; }
}
@media (max-width: 960px) {
  .months { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .hero { flex-direction: column; align-items: flex-start; }
  .stats { justify-content: flex-start; }
}
"""


GLASS_CSS = """
:root {
  --ink: #F6F9FF;
  --muted: rgba(224, 236, 255, 0.64);
  --line: rgba(255, 255, 255, 0.13);
  --accent: #64D2FF;
}
html { color-scheme: dark; }
body {
  min-height: 100vh; color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "PingFang SC", "Noto Sans CJK SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  background:
    radial-gradient(1000px 640px at 8% -8%, rgba(10, 132, 255, 0.50), transparent 62%),
    radial-gradient(880px 600px at 92% -4%, rgba(191, 90, 242, 0.38), transparent 64%),
    radial-gradient(780px 560px at 72% 94%, rgba(48, 209, 88, 0.14), transparent 64%),
    radial-gradient(720px 540px at 2% 82%, rgba(255, 159, 10, 0.14), transparent 64%),
    linear-gradient(152deg, #07162d 0%, #0a1124 44%, #050912 100%);
  background-attachment: fixed;
  -webkit-font-smoothing: antialiased;
}
.page { position: relative; max-width: 1240px; padding: 46px 38px 42px; }
.hero { border-bottom: 1px solid rgba(255, 255, 255, 0.12); padding-bottom: 28px; margin-bottom: 24px; }
.kicker { color: rgba(158, 222, 255, 0.75); font-weight: 600; letter-spacing: 0.24em; }
.hero h1 {
  font-family: inherit; font-weight: 700; font-size: clamp(60px, 8vw, 88px); line-height: 0.98;
  letter-spacing: -0.045em; color: #F8FBFF; text-shadow: 0 14px 44px rgba(0, 0, 0, 0.38);
}
.hero h1 span { font-size: 27px; letter-spacing: 0.12em; font-weight: 600; color: rgba(228, 244, 255, 0.86); margin-top: 12px; }
.lead { color: var(--muted); font-size: 16px; letter-spacing: 0.04em; margin-top: 16px; }
.stats { gap: 13px; }
.stat {
  min-width: 118px; padding: 15px 18px 14px; border-radius: 22px;
  background: linear-gradient(150deg, rgba(255, 255, 255, 0.16), rgba(255, 255, 255, 0.06) 52%, rgba(255, 255, 255, 0.10));
  border: 1px solid rgba(255, 255, 255, 0.18);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.42), inset 0 -1px 0 rgba(255, 255, 255, 0.06), 0 20px 48px rgba(0, 0, 0, 0.30);
  backdrop-filter: blur(28px) saturate(180%); -webkit-backdrop-filter: blur(28px) saturate(180%);
}
.stat b { font-family: inherit; font-weight: 700; font-size: 34px; letter-spacing: -0.04em; color: #F8FBFF; line-height: 1; }
.stat span { color: var(--muted); letter-spacing: 0.04em; }
.legend { gap: 8px 10px; margin-bottom: 22px; }
.legend li {
  gap: 7px; padding: 5px 11px; border-radius: 999px; color: rgba(238, 247, 255, 0.84); font-size: 12px;
  background: rgba(255, 255, 255, 0.065); border: 1px solid rgba(255, 255, 255, 0.12);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.20);
  backdrop-filter: blur(16px) saturate(160%); -webkit-backdrop-filter: blur(16px) saturate(160%);
}
.legend i { width: 9px; height: 9px; border-radius: 50%; box-shadow: 0 0 10px rgba(255, 255, 255, 0.25); }
.legend em { color: rgba(214, 232, 255, 0.46); }
.months { gap: 15px; }
.month {
  border-radius: 24px; padding: 16px 14px 14px; border: 1px solid rgba(255, 255, 255, 0.14);
  background: linear-gradient(158deg, rgba(255, 255, 255, 0.12), rgba(255, 255, 255, 0.04));
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), 0 18px 44px rgba(0, 0, 0, 0.24);
  backdrop-filter: blur(26px) saturate(175%); -webkit-backdrop-filter: blur(26px) saturate(175%);
  break-inside: avoid;
}
.month-head h2 { font-family: inherit; font-weight: 700; font-size: 20px; letter-spacing: 0.01em; color: #F5F9FF; }
.month-head small { color: rgba(210, 230, 255, 0.42); font-weight: 600; }
.weekdays span { color: rgba(220, 235, 255, 0.45); font-weight: 500; }
.day {
  border-radius: 12px; color: rgba(255, 255, 255, 0.94);
  background: color-mix(in srgb, var(--dot) 38%, rgba(255, 255, 255, 0.045)) !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.22), inset 0 0 0 0.5px rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
}
.day.empty { background: transparent !important; box-shadow: none; backdrop-filter: none; }
.day .num { font-weight: 650; color: rgba(255, 255, 255, 0.95); }
.day .lunar { color: rgba(232, 242, 255, 0.55); }
.day.special { box-shadow: inset 0 0 0 1.5px var(--dot), 0 0 14px color-mix(in srgb, var(--dot) 42%, transparent); }
.day.special .num { color: #fff; font-weight: 700; }
.day .dot { background: #fff; box-shadow: 0 0 8px var(--dot); }
.day .tag {
  color: #fff; font-weight: 650;
  background: color-mix(in srgb, var(--dot) 58%, #071221);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.22);
}
.highlights {
  margin-top: 30px; padding: 24px; border-radius: 28px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: linear-gradient(155deg, rgba(255, 255, 255, 0.11), rgba(255, 255, 255, 0.042));
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.30), 0 24px 60px rgba(0, 0, 0, 0.26);
  backdrop-filter: blur(28px) saturate(170%); -webkit-backdrop-filter: blur(28px) saturate(170%);
}
.highlights h2 { font-family: inherit; font-weight: 700; font-size: 22px; letter-spacing: -0.01em; color: #F7FAFF; margin-bottom: 12px; }
.highlights li { border-bottom: 1px solid rgba(255, 255, 255, 0.08); color: rgba(240, 247, 255, 0.86); }
.highlights time { font-family: inherit; font-weight: 700; color: #9FE2FF; font-variant-numeric: tabular-nums; }
.highlights b { color: #F8FBFF; }
.highlights span.msg { color: rgba(216, 232, 255, 0.55); }
footer { border-top: 1px solid rgba(255, 255, 255, 0.10); color: rgba(216, 232, 255, 0.45); }
@media (max-width: 960px) {
  .page { padding: 32px 20px 34px; }
  .months { gap: 12px; }
}
@media print {
  body { background: #07101c; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .month, .stat, .highlights { box-shadow: none; }
}
"""


def export_calendar_html(
    config: Config,
    packs: dict[str, Pack],
    year: int,
    output_path: Path | str,
    title: str | None = None,
) -> Path:
    """生成自包含的年度壁纸日历 HTML（可直接截图分享）。"""
    output_path = Path(output_path)
    plans = build_year_plan(config, packs, year)
    by_date = {p.date: p for p in plans}
    colors = _pack_colors(packs)
    default_color = "#8A8578"

    def color_of(plan: DayPlan) -> str:
        return colors.get(plan.pack, default_color)

    rotations = count_rotations(plans)
    specials = [p for p in plans if p.is_special]
    used_packs = sorted({p.pack for p in plans})

    page_title = title or f"{year} 我的壁纸日历"

    # 图例
    legend_items = []
    for pack_id in used_packs:
        pack = packs.get(pack_id)
        pack_title = pack.title if pack else pack_id
        count = sum(1 for p in plans if p.pack == pack_id)
        legend_items.append(
            f'<li><i style="background:{html.escape(colors.get(pack_id, default_color))}"></i>'
            f'{html.escape(pack_title)}<em>{count} 天</em></li>'
        )

    # 月份网格
    month_cards = []
    for month_index in range(1, 13):
        first_wd, n_days = calendar.monthrange(year, month_index)
        cells = ['<div class="day empty"></div>'] * first_wd
        for day_num in range(1, n_days + 1):
            d = date(year, month_index, day_num)
            plan = by_date[d]
            color = color_of(plan)
            tint = _rgba(color, 0.13)
            classes = ["day"]
            if plan.is_special:
                classes.append("special")
            style = f"--dot:{color};background:{tint};"
            tooltip_parts = [
                f"{month_index}月{day_num}日 {plan.weekday_cn}",
                plan.lunar_text,
                packs[plan.pack].title if plan.pack in packs else plan.pack,
            ]
            if plan.is_special:
                tooltip_parts.append(plan.label)
            if plan.message:
                tooltip_parts.append(plan.message)
            tooltip = html.escape(" · ".join(tooltip_parts), quote=True)

            inner = [
                f'<span class="num">{day_num}</span>',
                f'<span class="lunar">{html.escape(plan.lunar_day)}</span>',
            ]
            if plan.is_special:
                inner.append('<span class="dot"></span>')
                tag = plan.label[:3]
                inner.append(f'<span class="tag">{html.escape(tag)}</span>')
            cells.append(
                f'<div class="{" ".join(classes)}" style="{style}" title="{tooltip}">'
                + "".join(inner)
                + "</div>"
            )

        month_cards.append(
            f'''<article class="month">
  <div class="month-head"><h2>{MONTH_CN[month_index - 1]}</h2><small>{MONTH_EN[month_index - 1]} {year}</small></div>
  <div class="weekdays">{"".join(f"<span>{w}</span>" for w in WEEK_HEAD)}</div>
  <div class="days">{"".join(cells)}</div>
</article>'''
        )

    # 值得期待的日子
    highlight_items = []
    for plan in specials:
        d = plan.date
        msg = plan.message or ""
        highlight_items.append(
            f'<li><time>{d.month:02d}.{d.day:02d}</time><b>{html.escape(plan.label)}</b>'
            + (f'<span class="msg">{html.escape(msg)}</span>' if msg else "")
            + "</li>"
        )
    if not highlight_items:
        highlight_items.append("<li><b>今年没有配置单日特殊规则</b></li>")

    html_doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page_title)}</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='16' fill='%230A84FF'/%3E%3Ctext x='32' y='43' font-size='30' font-family='Arial' font-weight='700' fill='white' text-anchor='middle'%3E25%3C/text%3E%3C/svg%3E">
<style>{CSS}</style>
<style>{GLASS_CSS}</style>
<style>{APP_CSS}</style>
</head>
<body data-view="preview">
<main class="page">
{topbar_html("preview")}
  <header class="hero">
    <div class="hero-left">
      <p class="kicker">Wallpaper Calendar</p>
      <h1>{year}<br><span>我的壁纸日历</span></h1>
      <p class="lead">到什么日子，换什么壁纸。</p>
    </div>
    <div class="stats">
      <div class="stat"><b>{config.yearly_plan.changes_per_year if config.yearly_plan.enabled else "—"}</b><span>常规轮换 / 年</span></div>
      <div class="stat"><b>{len(specials)}</b><span>特殊日子</span></div>
      <div class="stat"><b>{rotations}</b><span>全年实际切换</span></div>
    </div>
  </header>

  <ul class="legend">{"".join(legend_items)}</ul>

  <section class="months">
    {"".join(month_cards)}
  </section>

  <section class="highlights">
    <h2>值得期待的日子</h2>
    <ul>{"".join(highlight_items)}</ul>
  </section>

  <footer>
    <span>{html.escape(config.title)} · {year}</span>
    <span>Generated by Wallpaper Calendar</span>
  </footer>
</main>
{EGG_HTML}
<script>{SHELL_CHILD_JS}</script>
</body>
</html>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html_doc, encoding="utf-8")
    return output_path