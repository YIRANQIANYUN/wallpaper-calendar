"""规则与年度计划引擎：决定某一天应该用哪个壁纸包的哪张壁纸。"""

from __future__ import annotations

import calendar as _calendar
import json
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from .calendar_cn import LunarInfo, get_lunar_info, spring_festival_offset
from .packs import Pack, pick_wallpaper

WEEKDAY_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
_MD_RE = re.compile(r"^(\d{1,2})-(\d{1,2})$")
_RANGE_RE = re.compile(r"^(\d{1,2})-(\d{1,2})\.\.(\d{1,2})-(\d{1,2})$")
_RULE_KINDS = ("date", "range", "solar_term", "lunar", "lunar_window", "anniversary")


class ConfigError(ValueError):
    """rules.json 配置错误。"""


@dataclass
class Rule:
    name: str
    kind: str                       # date | range | solar_term | lunar | lunar_window | anniversary
    value: Any
    pack: str | None = None
    wallpaper: str | None = None    # 可选：指定 pack 目录下的某一张图
    message: str | None = None
    priority: int = 0
    enabled: bool = True
    order: int = 0
    rotate: bool = False            # 区间内逐日轮换包内壁纸（节日多日窗口用）
    custom: bool = False            # 用户在年度日历里右键添加的生日 / 纪念日


@dataclass
class YearlyPlan:
    enabled: bool = True
    changes_per_year: int = 24
    pack: str | None = None


@dataclass
class Config:
    rules: list[Rule]
    fallback_pack: str = "default"
    yearly_plan: YearlyPlan = field(default_factory=YearlyPlan)
    notify: bool = True
    title: str = "壁纸日历"
    source_path: Path | None = None


@dataclass
class DayPlan:
    date: date
    pack: str
    wallpaper: str | None
    wallpaper_path: Path | None
    rule_name: str | None
    label: str
    message: str | None
    trigger: str                    # rule | ambient | slot | fallback | daily
    is_special: bool
    slot: int | None = None
    lunar_text: str = ""
    lunar_day: str = ""
    term: str | None = None

    @property
    def weekday_cn(self) -> str:
        return WEEKDAY_CN[self.date.weekday()]


# --------------------------------------------------------------------------
# 解析与校验
# --------------------------------------------------------------------------

def _parse_md(spec: str, where: str = "") -> tuple[int, int]:
    m = _MD_RE.match(spec.strip())
    if not m:
        raise ConfigError(f"{where}日期格式应为 MM-DD，收到：{spec!r}")
    month, day = int(m.group(1)), int(m.group(2))
    if not (1 <= month <= 12 and 1 <= day <= 31):
        raise ConfigError(f"{where}日期超出范围：{spec!r}")
    return month, day


def parse_rule(raw: dict[str, Any], order: int) -> Rule:
    if not isinstance(raw, dict):
        raise ConfigError(f"rules[{order}] 应为对象")
    conditions = [k for k in _RULE_KINDS if raw.get(k) not in (None, "", [])]
    if len(conditions) != 1:
        raise ConfigError(
            f"rules[{order}] 必须且只能设置 {_RULE_KINDS} 中的一项，"
            f"当前为 {conditions or '空'}"
        )
    kind = conditions[0]
    value = raw[kind]

    if kind in ("date", "lunar"):
        _parse_md(str(value), f"rules[{order}].{kind} ")
    elif kind == "lunar_window":
        if not isinstance(value, dict):
            raise ConfigError(f"rules[{order}].lunar_window 应为对象，例如 {{\"from\": -2, \"to\": 1}}")
        anchor = str(value.get("anchor") or "spring_festival").strip()
        if anchor != "spring_festival":
            raise ConfigError(f"rules[{order}].lunar_window.anchor 目前只支持 spring_festival")
        try:
            frm = int(value.get("from"))
            to = int(value.get("to"))
        except (TypeError, ValueError) as exc:
            raise ConfigError(f"rules[{order}].lunar_window 需要整数 from / to") from exc
        if frm > to:
            raise ConfigError(f"rules[{order}].lunar_window.from 不能大于 to")
        if abs(frm) > 30 or abs(to) > 30:
            raise ConfigError(f"rules[{order}].lunar_window 范围请不要超过正负 30 天")
    elif kind == "range":
        if not _RANGE_RE.match(str(value)):
            raise ConfigError(
                f"rules[{order}].range 格式应为 MM-DD..MM-DD，收到：{value!r}"
            )
    elif kind == "anniversary":
        if not isinstance(value, dict):
            raise ConfigError(f"rules[{order}].anniversary 应为对象")
        if not (value.get("lunar") or ("month" in value and "day" in value)):
            raise ConfigError(
                f"rules[{order}].anniversary 需要 month+day，或 lunar: \"MM-DD\""
            )
        if value.get("lunar"):
            _parse_md(str(value["lunar"]).lstrip("闰"), f"rules[{order}].anniversary.lunar ")

    priority = int(raw.get("priority", 0))
    return Rule(
        name=str(raw.get("name") or f"rule-{order}"),
        kind=kind,
        value=value,
        pack=raw.get("pack"),
        wallpaper=raw.get("wallpaper"),
        message=raw.get("message"),
        priority=priority,
        enabled=bool(raw.get("enabled", True)),
        order=order,
        rotate=bool(raw.get("rotate", False)),
    )


def load_config(path: Path | str) -> Config:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(f"找不到配置文件：{path}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{path} 不是合法 JSON：{exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError("rules.json 顶层应为对象")

    fallback = data.get("fallback", {})
    if isinstance(fallback, dict):
        fallback_pack = str(fallback.get("pack") or "default")
    else:
        fallback_pack = str(fallback or "default")

    yp_raw = data.get("yearly_plan") or {}
    if not isinstance(yp_raw, dict):
        raise ConfigError("yearly_plan 应为对象")
    try:
        changes = int(yp_raw.get("changes_per_year", 24))
    except (TypeError, ValueError) as exc:
        raise ConfigError("yearly_plan.changes_per_year 必须是整数") from exc
    if changes < 1 or changes > 366:
        raise ConfigError("yearly_plan.changes_per_year 需在 1 到 366 之间")
    yearly_plan = YearlyPlan(
        enabled=bool(yp_raw.get("enabled", True)),
        changes_per_year=changes,
        pack=yp_raw.get("pack"),
    )

    raw_rules = data.get("rules") or []
    if not isinstance(raw_rules, list):
        raise ConfigError("rules 应为数组")
    rules = [parse_rule(r, i) for i, r in enumerate(raw_rules)]

    return Config(
        rules=rules,
        fallback_pack=fallback_pack,
        yearly_plan=yearly_plan,
        notify=bool(data.get("notify", True)),
        title=str(data.get("title") or "壁纸日历"),
        source_path=path,
    )


# --------------------------------------------------------------------------
# 匹配逻辑
# --------------------------------------------------------------------------

def _match_md(spec: str, d: date) -> bool:
    month, day = _parse_md(spec)
    return (d.month, d.day) == (month, day)


def _match_lunar(spec: str, info: LunarInfo) -> bool:
    raw = str(spec).strip()
    want_leap = raw.startswith("闰")
    if want_leap:
        raw = raw[1:]
    month, day = _parse_md(raw)
    return (
        info.month == month
        and info.day == day
        and info.is_leap == want_leap
    )


def _safe_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _match_range(spec: str, d: date) -> date | None:
    """range 命中时返回本次区间的起始日期，否则返回 None。"""
    m = _RANGE_RE.match(str(spec))
    if not m:
        return None
    a = (int(m.group(1)), int(m.group(2)))
    b = (int(m.group(3)), int(m.group(4)))
    md = (d.month, d.day)

    if a <= b:
        if a <= md <= b:
            return _safe_date(d.year, *a)
        return None

    # 跨年区间，如 12-01..02-28
    if md >= a:
        return _safe_date(d.year, *a)
    if md <= b:
        return _safe_date(d.year - 1, *a)
    return None


def _match_anniversary(spec: dict[str, Any], d: date, info: LunarInfo) -> dict[str, Any] | None:
    since = spec.get("since")
    lunar_spec = spec.get("lunar")
    if lunar_spec:
        if not _match_lunar(str(lunar_spec), info):
            return None
        years = (info.lunar_year - int(since)) if since is not None else None
    else:
        month, day = int(spec["month"]), int(spec["day"])
        if (d.month, d.day) != (month, day):
            return None
        years = (d.year - int(since)) if since is not None else None
    if years is not None and years < 0:
        return None
    return {"years": years} if years is not None else {}


def _match_single(rule: Rule, d: date, info: LunarInfo) -> dict[str, Any] | None:
    if rule.kind == "date":
        return {} if _match_md(str(rule.value), d) else None
    if rule.kind == "solar_term":
        spec = str(rule.value)
        if spec == "*":
            return {"term": info.jieqi} if info.jieqi else None
        return {"term": info.jieqi} if info.jieqi == spec else None
    if rule.kind == "lunar":
        return {} if _match_lunar(str(rule.value), info) else None
    if rule.kind == "lunar_window":
        spec = rule.value if isinstance(rule.value, dict) else {}
        try:
            frm, to = int(spec.get("from")), int(spec.get("to"))
        except (TypeError, ValueError):
            return None
        offset = spring_festival_offset(d, info)
        if frm <= offset <= to:
            return {"window_index": offset - frm}
        return None
    if rule.kind == "anniversary":
        return _match_anniversary(rule.value, d, info)
    return None


def _match_ambient(rule: Rule, d: date) -> date | None:
    if rule.kind == "range":
        return _match_range(str(rule.value), d)
    return None


def _sorted_rules(rules: list[Rule]) -> list[Rule]:
    return sorted(
        (r for r in rules if r.enabled),
        key=lambda r: (-r.priority, r.order),
    )


def _best_single(config: Config, d: date, info: LunarInfo):
    for rule in _sorted_rules(config.rules):
        if rule.kind == "range":
            continue
        extra = _match_single(rule, d, info)
        if extra is not None:
            return rule, extra
    return None


def _best_ambient(config: Config, d: date):
    for rule in _sorted_rules(config.rules):
        if rule.kind != "range":
            continue
        start = _match_ambient(rule, d)
        if start is not None:
            return rule, start
    return None


# --------------------------------------------------------------------------
# 生成当日计划
# --------------------------------------------------------------------------

def _build_ctx(d: date, info: LunarInfo, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    ctx: dict[str, Any] = {
        "date": d.isoformat(),
        "year": d.year,
        "month": d.month,
        "day": d.day,
        "weekday": WEEKDAY_CN[d.weekday()],
        "lunar": info.text,
        "lunar_text": info.text,
        "term": info.jieqi or "",
    }
    if extra:
        ctx.update(extra)
    return ctx


def _format_message(template: str | None, ctx: dict[str, Any]) -> str | None:
    if not template:
        return None
    try:
        return template.format(**ctx)
    except (KeyError, IndexError, ValueError):
        return template


def _make_plan(
    config: Config,
    packs: dict[str, Pack],
    d: date,
    info: LunarInfo,
    *,
    pack_id: str,
    seed: str,
    trigger: str,
    is_special: bool,
    ctx: dict[str, Any],
    rule_name: str | None = None,
    label: str | None = None,
    explicit: str | None = None,
    slot: int | None = None,
    message_template: str | None = None,
    rotate_index: int | None = None,
) -> DayPlan:
    pack = packs.get(pack_id)
    if pack is None:
        fallback = packs.get(config.fallback_pack)
        if fallback is not None:
            pack = fallback
            pack_id = fallback.id

    wallpaper_path: Path | None = None
    wallpaper_name: str | None = None

    if explicit and pack is not None:
        candidate = Path(explicit)
        if not candidate.is_absolute():
            candidate = pack.directory / explicit
        if candidate.exists():
            wallpaper_path = candidate
            wallpaper_name = candidate.name

    if wallpaper_path is None and pack is not None and pack.wallpapers:
        if rotate_index is not None:
            # 节日多日窗口：按区间内第几天顺序轮换，保证相邻两天不撞图
            chosen = pack.wallpapers[rotate_index % len(pack.wallpapers)]
        else:
            chosen = pick_wallpaper(pack, seed)
        wallpaper_path = chosen
        wallpaper_name = chosen.name

    message = (
        _format_message(message_template, ctx)
        if trigger in ("rule", "ambient")
        else None
    )

    resolved_label = label or rule_name or (pack.title if pack else pack_id)

    return DayPlan(
        date=d,
        pack=pack_id,
        wallpaper=wallpaper_name,
        wallpaper_path=wallpaper_path,
        rule_name=rule_name,
        label=resolved_label,
        message=message,
        trigger=trigger,
        is_special=is_special,
        slot=slot,
        lunar_text=info.text,
        lunar_day=info.day_cn,
        term=info.jieqi,
    )


def resolve_day(config: Config, packs: dict[str, Pack], d: date) -> DayPlan:
    """计算公历日期 d 当天的壁纸计划（无状态、可重复计算）。"""
    info = get_lunar_info(d)
    base_ctx = _build_ctx(d, info)

    # 1) 单日事件规则（节日 / 农历 / 节气 / 纪念日）优先级最高
    single = _best_single(config, d, info)
    if single is not None:
        rule, extra = single
        ctx = {**base_ctx, **extra}
        label = extra.get("term") if rule.kind == "solar_term" else rule.name
        return _make_plan(
            config, packs, d, info,
            pack_id=rule.pack or config.fallback_pack,
            seed=f"rule:{rule.name}:{d.isoformat()}",
            trigger="rule",
            is_special=True,
            ctx=ctx,
            rule_name=rule.name,
            label=label,
            explicit=rule.wallpaper,
            message_template=rule.message,
            rotate_index=extra.get("window_index") if rule.kind == "lunar_window" else None,
        )

    ambient_today = _best_ambient(config, d)

    # 节日多日窗口（圣诞 4 天 / 元旦 2 天 / 国庆 7 天）：每天轮换一张，
    # 不参与年度 24 槽位切分，否则整段窗口可能被年度计划吞成同一张。
    if ambient_today is not None and ambient_today[0].rotate:
        rule, start = ambient_today
        return _make_plan(
            config, packs, d, info,
            pack_id=rule.pack or config.fallback_pack,
            seed=f"rotate:{rule.name}:{d.isoformat()}",
            trigger="ambient",
            is_special=True,
            ctx=base_ctx,
            rule_name=rule.name,
            label=rule.name,
            message_template=rule.message,
            rotate_index=max(0, (d - start).days),
        )

    yp = config.yearly_plan

    # 2) 未启用年度计划：按区间规则选包，每天确定性选图
    if not yp.enabled:
        if ambient_today is not None:
            rule, start = ambient_today
            return _make_plan(
                config, packs, d, info,
                pack_id=rule.pack or config.fallback_pack,
                seed=f"ambient:{rule.name}:{start.isoformat()}",
                trigger="ambient",
                is_special=False,
                ctx=base_ctx,
                rule_name=rule.name,
                label=rule.name,
                message_template=rule.message,
            )
        return _make_plan(
            config, packs, d, info,
            pack_id=yp.pack or config.fallback_pack,
            seed=f"daily:{d.isoformat()}",
            trigger="daily",
            is_special=False,
            ctx=base_ctx,
        )

    # 3) 年度计划：把一年切成 N 个槽，每个槽位固定一张壁纸
    n = yp.changes_per_year
    days_in_year = 366 if _calendar.isleap(d.year) else 365
    doy = d.timetuple().tm_yday
    slot = (doy - 1) * n // days_in_year
    slot_start_doy = (slot * days_in_year + n - 1) // n + 1
    slot_start = date(d.year, 1, 1) + timedelta(days=slot_start_doy - 1)

    ambient_slot = _best_ambient(config, slot_start)

    def _ambient_key(found) -> tuple[str, str] | None:
        if found is None:
            return None
        rule, _start = found
        return (rule.name, rule.pack or config.fallback_pack)

    # 区间规则在槽位中途开始（如 12-20 圣诞季）：从区间开始当天起固定用该包
    if ambient_today is not None and _ambient_key(ambient_today) != _ambient_key(ambient_slot):
        rule, start = ambient_today
        return _make_plan(
            config, packs, d, info,
            pack_id=rule.pack or config.fallback_pack,
            seed=f"ambient:{rule.name}:{start.isoformat()}",
            trigger="ambient",
            is_special=False,
            ctx=base_ctx,
            rule_name=rule.name,
            label=rule.name,
            slot=slot,
            message_template=rule.message,
        )

    # 区间规则在槽位中途结束：回落到年度计划包 / 默认包
    if ambient_today is not None:
        rule, _start = ambient_today
        return _make_plan(
            config, packs, d, info,
            pack_id=rule.pack or config.fallback_pack,
            seed=f"slot:{d.year}:{slot}",
            trigger="slot",
            is_special=False,
            ctx=base_ctx,
            rule_name=rule.name,
            label=rule.name,
            slot=slot,
        )

    return _make_plan(
        config, packs, d, info,
        pack_id=yp.pack or config.fallback_pack,
        seed=f"slot:{d.year}:{slot}",
        trigger="slot",
        is_special=False,
        ctx=base_ctx,
        slot=slot,
    )