"""中国农历、节气与节日信息（基于 lunar_python）。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from lunar_python import Lunar, Solar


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


def spring_festival_offset(d: date, info: LunarInfo | None = None) -> int:
    """返回 d 距当年（或即将到来的）农历正月初一的天数。

    除夕为 -1，正月初一为 0，正月初二为 1；跨农历年时也能算对。
    """
    info = info or get_lunar_info(d)
    lunar_year = info.lunar_year + (1 if info.month == 12 else 0)
    solar = Lunar.fromYmd(lunar_year, 1, 1).getSolar()
    cny = date(solar.getYear(), solar.getMonth(), solar.getDay())
    return (d - cny).days