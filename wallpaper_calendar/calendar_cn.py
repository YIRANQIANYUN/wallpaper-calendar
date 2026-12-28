"""中国农历、节气与节日信息（基于 lunar_python）。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from lunar_python import Solar


@dataclass(frozen=True)
class LunarInfo:
    lunar_year: int
    month: int          # 1-12（闰月时 is_leap=True）
    day: int
    is_leap: bool
    jieqi: str | None   # 当天是节气时返回节气名，如“冬至”
    day_cn: str         # 农历日名，如“十七”
    lunar_festivals: tuple[str, ...]
    solar_festivals: tuple[str, ...]
    text: str           # 例如“农历冬月十七”


def get_lunar_info(d: date) -> LunarInfo:
    """返回公历日期 d 对应的农历、节气、节日信息。"""
    solar = Solar.fromYmd(d.year, d.month, d.day)
    lunar = solar.getLunar()

    raw_month = lunar.getMonth()
    is_leap = raw_month < 0
    month = abs(raw_month)
    day = lunar.getDay()
    jieqi = lunar.getJieQi() or None
    day_cn = lunar.getDayInChinese()
    month_cn = lunar.getMonthInChinese()

    lunar_festivals = tuple(lunar.getFestivals() or [])
    solar_festivals = tuple(solar.getFestivals() or [])

    return LunarInfo(
        lunar_year=lunar.getYear(),
        month=month,
        day=day,
        is_leap=is_leap,
        jieqi=jieqi,
        day_cn=day_cn,
        lunar_festivals=lunar_festivals,
        solar_festivals=solar_festivals,
        text=f"农历{month_cn}月{day_cn}",
    )