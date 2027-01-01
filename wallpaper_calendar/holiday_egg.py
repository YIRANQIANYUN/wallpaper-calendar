"""节日彩蛋：新年问候与春节祝福。

只在指定日期首次打开主界面时弹一次，同一设备同一天不重复打扰。
判断基于真实农历，因此春节窗口会随每年除夕 / 初一自动移动。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .calendar_cn import get_lunar_info, spring_festival_offset


@dataclass(frozen=True)
class HolidayEgg:
    key: str
    kicker: str
    title: str
    message: str
    badge: str
    accent: str
    sign: str = "壁纸日历 · LIYI（李意）"


NEW_YEAR_EGG = HolidayEgg(
    key="new-year",
    kicker="NEW YEAR · 新年彩蛋",
    title="新年好",
    message="新的一年，祝你身体健康、平安顺心。\n愿每个平常日子，都有喜欢的壁纸陪你。",
    badge="新",
    accent="#3D7BFF",
)

SPRING_FESTIVAL_EGG = HolidayEgg(
    key="spring-festival",
    kicker="SPRING FESTIVAL · 春节彩蛋",
    title="春节快乐",
    message="新的一年，愿你平安顺遂，\n和家人团团圆圆、开开心心。",
    badge="春",
    accent="#D84A3A",
)


def egg_for_date(d: date) -> HolidayEgg | None:
    """返回 d 当天应该出现的节日彩蛋；没有则返回 None。"""
    info = get_lunar_info(d)
    offset = spring_festival_offset(d, info)
    # 腊月廿八 ~ 正月初二：覆盖 2027 年的 2 月 4 日 ~ 2 月 7 日
    if -2 <= offset <= 1:
        return SPRING_FESTIVAL_EGG
    # 1 月 ~ 3 月：新年问候
    if 1 <= d.month <= 3:
        return NEW_YEAR_EGG
    return None
