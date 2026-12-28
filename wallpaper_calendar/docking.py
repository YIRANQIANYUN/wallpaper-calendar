"""伴随面板的贴合几何与脱离逻辑（纯 Python，可在非 Windows 上单测）。

实际窗口层只需要把这里算出来的矩形交给 SetWindowPos：
- Wallpaper Engine 主界面移动时：调用 dock_panel 得到紧贴位置；
- 拖动面板时：调用 find_snap_side 判断是否靠近 WE 左右边缘；
- 点「脱离」时：调用 detach_rect 得到向外滑出的落点，配合缓动做动效。
"""

from __future__ import annotations

from dataclasses import dataclass

SNAP_DISTANCE = 28.0
MIN_OVERLAP = 40.0
DETACH_DISTANCE = 26.0


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    def translated(self, dx: float, dy: float) -> "Rect":
        return Rect(self.x + dx, self.y + dy, self.w, self.h)


@dataclass(frozen=True)
class DockResult:
    rect: Rect
    side: str          # "right" | "left"
    snapped: bool = True


def clamp_rect(rect: Rect, work: Rect) -> Rect:
    """把矩形限制在工作区（多显示器时 work.x/y 可能为负数）。"""
    max_x = max(work.x, work.right - rect.w)
    max_y = max(work.y, work.bottom - rect.h)
    return Rect(
        x=min(max(rect.x, work.x), max_x),
        y=min(max(rect.y, work.y), max_y),
        w=rect.w,
        h=rect.h,
    )


def dock_panel(
    we: Rect,
    panel_w: float,
    panel_h: float,
    work: Rect,
    *,
    gap: float = 0.0,
) -> DockResult:
    """计算面板紧贴 Wallpaper Engine 窗口的位置：优先右侧，放不下再放左侧。"""
    right_space = work.right - we.right
    left_space = we.x - work.x
    if right_space >= panel_w + gap:
        side = "right"
    elif left_space >= panel_w + gap:
        side = "left"
    else:
        side = "right" if right_space >= left_space else "left"

    if side == "right":
        x = we.right + gap
    else:
        x = we.x - gap - panel_w

    y = min(max(we.y, work.y), max(work.y, work.bottom - panel_h))
    rect = clamp_rect(Rect(x, y, panel_w, panel_h), work)
    return DockResult(rect=rect, side=side)


def find_snap_side(
    panel: Rect,
    we: Rect,
    *,
    snap_distance: float = SNAP_DISTANCE,
    min_overlap: float = MIN_OVERLAP,
) -> str | None:
    """面板被拖到 WE 左/右边缘附近时返回吸附方向，否则返回 None。"""
    overlap_vertical = min(panel.bottom, we.bottom) - max(panel.y, we.y)
    if overlap_vertical < min_overlap:
        return None
    if abs(panel.x - we.right) <= snap_distance:
        return "right"
    if abs(panel.right - we.x) <= snap_distance:
        return "left"
    return None


def detach_rect(
    docked: Rect,
    side: str,
    work: Rect,
    *,
    distance: float = DETACH_DISTANCE,
) -> Rect:
    """脱离动效的落点：从贴合边向外滑出 distance 像素，并限制在工作区内。"""
    dx = distance if side == "right" else -distance
    return clamp_rect(docked.translated(dx, 0), work)


def ease_out_cubic(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return 1.0 - (1.0 - t) ** 3