"""把 Wallpaper Engine 工坊壁纸按名称/标签自动归类到推荐分组。

规则刻意保持保守：
- 名称关键词权重高（命中一个算 10 分），标签权重低（命中一个算 1 分）；
- 不用「夏」「冬」「雪」「爱」这类单字关键词，避免「夏目友人帐」被误判成夏日；
- 没有任何命中就返回 None，由 UI 放到最底部「未归类」让用户自己选。
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Iterable, Sequence, TypeVar

UNCATEGORIZED_ID = "uncategorized"
UNCATEGORIZED_TITLE = "未归类"

T = TypeVar("T")


@dataclass(frozen=True)
class Category:
    id: str
    title: str
    keywords: tuple[str, ...]
    priority: int = 50
    accent: str = "#8A8578"
    description: str = ""


CATEGORIES: tuple[Category, ...] = (
    Category(
        id="christmas", title="圣诞系列", priority=100, accent="#B5523B",
        description="圣诞、平安夜、麋鹿、雪橇等冬日节日氛围",
        keywords=(
            "圣诞", "聖誕", "圣诞节", "圣诞夜", "圣诞树", "圣诞老人", "平安夜",
            "麋鹿", "驯鹿", "雪橇", "姜饼", "圣诞礼物", "圣诞帽",
            "christmas", "xmas", "santa", "reindeer", "sleigh", "snowman",
            "gingerbread", "merry christmas",
        ),
    ),
    Category(
        id="solar-terms", title="节气系列", priority=90, accent="#4C8279",
        description="二十四节气与当天的时令气息",
        keywords=(
            "节气", "二十四节气", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨",
            "立夏", "小满", "芒种", "夏至", "小暑", "大暑", "立秋", "处暑",
            "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪", "冬至",
            "小寒", "大寒", "solar term", "solar terms", "24 solar terms",
        ),
    ),
    Category(
        id="festival-cn", title="中式节日", priority=85, accent="#A84A3C",
        description="春节、元宵、端午、七夕、中秋等传统节日",
        keywords=(
            "春节", "新春", "过年", "除夕", "年夜饭", "元宵", "汤圆", "端午",
            "粽子", "龙舟", "七夕", "中秋", "月饼", "嫦娥", "灯笼", "红灯笼",
            "福字", "春联", "剪纸", "庙会", "舞龙", "舞狮",
            "chinese new year", "lunar new year", "dragon boat", "mid-autumn",
        ),
    ),
    Category(
        id="summer", title="夏日系列", priority=80, accent="#4E94A8",
        description="夏天、海边、汽水、泳池与盛夏阳光",
        keywords=(
            "夏日", "夏天", "夏季", "盛夏", "仲夏", "初夏", "暑", "海滩", "海边",
            "沙滩", "泳池", "汽水", "西瓜", "冰淇淋", "冰棍", "遮阳伞", "比基尼",
            "夏祭", "花火", "乘凉",
            "summer", "beach", "seaside", "pool", "sunny", "sunshine",
            "ocean", "watermelon", "ice cream", "vacation", "tropical",
        ),
    ),
    Category(
        id="winter", title="冬日系列", priority=80, accent="#6C8AA6",
        description="冬天、雪景、壁炉与暖饮",
        keywords=(
            "冬日", "冬天", "冬季", "寒冬", "初冬", "深冬", "严寒", "初雪",
            "雪景", "雪夜", "雪花", "雪山", "雪地", "下雪", "冰雪", "冰川",
            "暖炉", "壁炉", "热可可",
            "winter", "snow", "snowy", "snowfall", "ice", "frost", "frozen",
            "fireplace",
        ),
    ),
    Category(
        id="spring", title="春日系列", priority=75, accent="#6F9E6B",
        description="春天、樱花、花开与踏青",
        keywords=(
            "春日", "春天", "春季", "开春", "暖春", "仲春", "樱花", "樱花树",
            "桃花", "杏花", "赏花", "踏青", "花海", "蝴蝶",
            "spring", "sakura", "cherry blossom", "blossom", "flower field",
            "butterfly",
        ),
    ),
    Category(
        id="autumn", title="秋日系列", priority=75, accent="#C07A3E",
        description="秋天、枫叶、银杏与丰收",
        keywords=(
            "秋日", "秋天", "秋季", "金秋", "深秋", "初秋", "落叶", "枫叶",
            "红枫", "枫树", "银杏", "丰收", "麦田",
            "autumn", "fall", "maple", "maple leaf", "leaves", "harvest", "ginkgo",
        ),
    ),
    Category(
        id="festival", title="节日庆典", priority=70, accent="#C9963E",
        description="元旦、情人节、万圣节、生日、烟花等庆典",
        keywords=(
            "元旦", "跨年", "新年", "情人节", "万圣节", "万圣夜", "南瓜", "幽灵",
            "感恩节", "火鸡", "国庆", "生日", "蛋糕", "派对", "烟花", "焰火",
            "庆典", "嘉年华", "婚礼",
            "new year", "happy new year", "valentine", "valentines", "halloween",
            "pumpkin", "thanksgiving", "birthday", "party", "firework",
            "fireworks", "celebration", "carnival", "wedding",
        ),
    ),
    Category(
        id="anniversary", title="纪念日", priority=65, accent="#A85A63",
        description="纪念日、周年、恋爱与告白",
        keywords=(
            "纪念日", "纪念", "周年", "恋爱", "情侣", "告白", "求婚", "蜜月",
            "甜蜜", "回忆", "相伴", "在一起",
            "anniversary", "couple", "romantic",
        ),
    ),
    Category(
        id="default", title="日常留白", priority=40, accent="#8A8578",
        description="极简、纯色、渐变与治愈系日常",
        keywords=(
            "极简", "简约", "纯色", "留白", "渐变", "抽象", "几何", "治愈",
            "清新", "森林", "森系", "植物", "绿植", "护眼", "低饱和",
            "minimal", "minimalist", "gradient", "abstract", "geometric",
            "simple", "clean", "plant", "forest", "pastel",
        ),
    ),
)

CATEGORY_BY_ID: dict[str, Category] = {category.id: category for category in CATEGORIES}


def _normalize(text: object) -> str:
    return unicodedata.normalize("NFKC", str(text or "")).casefold()


def _compact(text: object) -> str:
    return re.sub(r"[\s\W_]+", "", _normalize(text), flags=re.UNICODE)


def _ascii_tokens(text: object) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", _normalize(text)))


def _ascii_padded(text: object) -> str:
    return " " + " ".join(re.findall(r"[a-z0-9]+", _normalize(text))) + " "


def _keyword_matches(keyword: str, compact: str, tokens: set[str], padded: str) -> bool:
    kw = _normalize(keyword).strip()
    if not kw:
        return False
    if re.search(r"[a-z0-9]", kw):
        if " " in kw:
            phrase = " " + " ".join(re.findall(r"[a-z0-9]+", kw)) + " "
            return phrase in padded
        return kw in tokens
    return _compact(kw) in compact


def classify_text(title: str, tags: Sequence[str] | str = ()) -> str | None:
    """按标题关键词（主）+ 标签（辅）返回分类 id；无法识别返回 None。"""
    if isinstance(tags, str):
        tags = (tags,)
    tag_list = [str(tag) for tag in tags if tag]
    compact = _compact(title)
    tokens = _ascii_tokens(title)
    padded = _ascii_padded(title)

    best_id: str | None = None
    best_score = 0
    best_priority = -1
    for category in CATEGORIES:
        title_hits = sum(
            1 for keyword in category.keywords
            if _keyword_matches(keyword, compact, tokens, padded)
        )
        tag_hits = 0
        for tag in tag_list:
            tag_compact = _compact(tag)
            tag_tokens = _ascii_tokens(tag)
            tag_padded = _ascii_padded(tag)
            if any(
                _keyword_matches(keyword, tag_compact, tag_tokens, tag_padded)
                for keyword in category.keywords
            ):
                tag_hits += 1
        score = title_hits * 10 + tag_hits
        if score > 0 and (score > best_score or (score == best_score and category.priority > best_priority)):
            best_id = category.id
            best_score = score
            best_priority = category.priority
    return best_id


def classify_project(project: object) -> str | None:
    """对 WeProject 或任何带 title / tags 属性的对象分类。"""
    title = str(getattr(project, "title", "") or "")
    tags = getattr(project, "tags", ()) or ()
    return classify_text(title, tags)


def group_projects(projects: Iterable[T]) -> dict[str, list[T]]:
    """分组结果按 CATEGORIES 顺序排列，「未归类」固定放在最后。"""
    buckets: dict[str, list[T]] = {category.id: [] for category in CATEGORIES}
    buckets[UNCATEGORIZED_ID] = []
    for project in projects:
        category_id = classify_project(project)
        buckets[category_id or UNCATEGORIZED_ID].append(project)
    return buckets


def category_title(category_id: str) -> str:
    if category_id == UNCATEGORIZED_ID:
        return UNCATEGORIZED_TITLE
    category = CATEGORY_BY_ID.get(category_id)
    return category.title if category else category_id