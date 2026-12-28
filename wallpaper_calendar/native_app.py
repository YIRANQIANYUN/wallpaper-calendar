"""壁纸日历 · 原生 Windows 桌面程序（PySide6）。

不是浏览器套壳：窗口、绘制、拖拽、上传、日程与日历全部由 Qt 原生控件完成。
"""

from __future__ import annotations

import ctypes
import json
import math
import os
import random
import shutil
import sys
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import (
    QByteArray,
    QEasingCurve,
    QEvent,
    QEventLoop,
    QMimeData,
    QParallelAnimationGroup,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    QThread,
    QTimer,
    QUrl,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QCursor,
    QDrag,
    QFont,
    QFontMetrics,
    QIcon,
    QImage,
    QImageReader,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QApplication,
    QBoxLayout,
    QDialog,
    QFileDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QScrollArea,
    QScrollBar,
    QSizeGrip,
    QSizePolicy,
    QSlider,
    QStackedWidget,
    QStyle,
    QStyleOptionSlider,
    QStyledItemDelegate,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from . import wallpaper_engine as we
from . import workshop_catalog as wc
from .classify import CATEGORIES, UNCATEGORIZED_ID, UNCATEGORIZED_TITLE, classify_text
from .packs import Pack, load_packs
from .planner import build_year_plan, iter_changes
from .rules import DayPlan, load_config, resolve_day
from .switcher import set_wallpaper

try:
    from PySide6.QtMultimedia import QMediaPlayer, QVideoSink
except Exception:  # pragma: no cover
    QMediaPlayer = None
    QVideoSink = None
try:
    from PySide6.QtMultimediaWidgets import QVideoWidget
except Exception:  # pragma: no cover
    QVideoWidget = None


CARD_MIME = "application/x-wallpaper-calendar-card"
APP_NAME = "壁纸日历"
TOPBAR_H = 64
MINI_W, MINI_H = 244, 340
MAIN_W, MAIN_H = 1280, 720
MAIN_MIN_W, MAIN_MIN_H = 780, 520
VIDEO_EXTS = {".mp4", ".webm", ".mov", ".m4v", ".ogv", ".avi"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".avif"}

PALETTES = {
    "dark": {
        # 深石墨底：中性石墨 + 极轻的冷暖环境光，克制、无霓虹；
        # 斜向天光带为液态玻璃的边缘折射提供可弯折的光线结构
        "window1": "#1A1C22", "window2": "#0A0B0E",
        "glow1": QColor(112, 142, 184, 66), "glow2": QColor(150, 140, 126, 38),
        "glow3": QColor(54, 60, 72, 46),
        "border": QColor(255, 255, 255, 44),
        "text": "#F5F5F7", "muted": "#A9ADB6", "faint": "#7E838D",
        "icon": "#F2F2F4",
        "panel": QColor(255, 255, 255, 14),
        "panel_top": QColor(255, 255, 255, 26), "panel_bottom": QColor(255, 255, 255, 8),
        "panel_border": QColor(255, 255, 255, 38),
        "panel_hover": QColor(255, 255, 255, 22),
        "panel_top_hover": QColor(255, 255, 255, 38), "panel_bottom_hover": QColor(255, 255, 255, 14),
        "panel_border_hover": QColor(255, 255, 255, 70),
        "panel_highlight": QColor(255, 255, 255, 64), "panel_shadow": QColor(0, 0, 0, 138),
        "panel_sheen": 16, "panel_gloss": 0,
        # 扁平端（折射强度 0%）：Win11 式不透明卡片 + 发丝描边 + 轻阴影，不参与透明度缩放
        "flat": QColor(33, 35, 41, 255), "flat_hover": QColor(44, 46, 53, 255),
        "flat_border": QColor(255, 255, 255, 26), "flat_top": QColor(26, 28, 33, 244),
        "thumb_bg": QColor(26, 28, 33, 224),
        "chip_bg": QColor(255, 255, 255, 18), "chip_border": QColor(255, 255, 255, 32),
        "topbar_bg": QColor(255, 255, 255, 16), "topbar_border": QColor(255, 255, 255, 34),
        "glass_top": QColor(29, 31, 36, 200), "glass_bottom": QColor(18, 20, 24, 176),
        "glass_hi": QColor(255, 255, 255, 56), "glass_line": QColor(255, 255, 255, 20),
        "tabs_bg": "rgba(118, 122, 132, 0.22)", "tabs_border": "rgba(255, 255, 255, 0.08)",
        "drop_bg": QColor(10, 132, 255, 30),
        "menu_bg": "rgba(31, 32, 37, 0.97)", "menu_hover": "rgba(255, 255, 255, 0.09)",
        "menu_border": "rgba(255, 255, 255, 0.12)",
        "input_bg": "#17191E", "input_border": "rgba(255, 255, 255, 0.14)",
        "accent": "#64A8FF", "accent2": "#0A84FF", "accent_text": "#FFFFFF",
        "primary_from": "#3B9BFF", "primary_mid": "#1683F5", "primary_to": "#0A6FE3",
        "primary_hover_from": "#56ACFF", "primary_hover_mid": "#2B92FF", "primary_hover_to": "#147BF0",
        "primary_pressed_from": "#2F8FF2", "primary_pressed_mid": "#0F78E8", "primary_pressed_to": "#0860CF",
        "primary_border": "rgba(255, 255, 255, 0.16)", "primary_hover_border": "rgba(255, 255, 255, 0.26)",
        "primary_disabled_bg": "rgba(255, 255, 255, 0.075)", "primary_disabled_border": "rgba(255, 255, 255, 0.12)",
        "primary_disabled_fg": "#C3C7CF",
        "disabled_bg": "rgba(255, 255, 255, 0.045)", "disabled_border": "rgba(255, 255, 255, 0.09)",
        "disabled_fg": "#8E939D",
        "ok": "#32D74B", "warn": "#FFD60A", "danger": "#FF453A",
        "auto_fg": "#8FE9B0", "auto_bg": QColor(48, 209, 88, 24),
        "manual_fg": "#FFDF9E", "manual_bg": QColor(255, 214, 10, 26),
        "upload_fg": "#A9CBFF", "upload_bg": QColor(10, 132, 255, 28),
        "uncat_bg": QColor(255, 255, 255, 11), "uncat_border": QColor(255, 255, 255, 44),
        "today": QColor(10, 132, 255, 44),
        "scroll_handle": "rgba(235, 235, 245, 0.24)",
        "btn_bg": "rgba(255, 255, 255, 0.085)", "btn_border": "rgba(255, 255, 255, 0.12)",
        "btn_hover": "rgba(255, 255, 255, 0.14)", "btn_hover_border": "rgba(255, 255, 255, 0.22)",
        "tab_active": "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(255, 255, 255, 0.22), stop:1 rgba(255, 255, 255, 0.12))",
        "tab_active_fg": "#FFFFFF",
        "tab_active_border": "rgba(255, 255, 255, 0.16)",
        "tab_fg": "rgba(235, 235, 245, 0.66)",
        "tab_hover_bg": "rgba(255, 255, 255, 0.08)", "tab_hover_fg": "#FFFFFF",
        "tab_active_from": QColor(255, 255, 255, 56), "tab_active_to": QColor(255, 255, 255, 28),
        "tab_active_border_c": QColor(255, 255, 255, 46),
        "tab_hover_c": QColor(255, 255, 255, 20),
        "tab_idle_fg": QColor(235, 235, 245, 165), "tab_hover_fg_c": QColor(255, 255, 255, 235),
        "tab_active_fg_c": QColor(255, 255, 255, 255),
        "qss_muted": "#A9ADB6", "qss_text": "#F5F5F7",
        "qss_row": "rgba(255, 255, 255, 0.05)",
        "qss_toast_bg": "rgba(32, 33, 38, 0.96)", "qss_toast_fg": "#F5F5F7",
        "qss_dialog_bg": "#1B1D22",
    },
    "light": {
        # 雾白磨砂底：中性白 + 淡冷暖空气感；玻璃 tint 略降透明，让边缘折射透出来
        "window1": "#F6F7F9", "window2": "#E3E6EC",
        "glow1": QColor(186, 208, 234, 118), "glow2": QColor(240, 226, 210, 96),
        "glow3": QColor(204, 214, 226, 66),
        "border": QColor(60, 60, 67, 36),
        "text": "#1D1D1F", "muted": "#5E6068", "faint": "#858890",
        "icon": "#1D1D1F",
        "panel": QColor(255, 255, 255, 140),
        "panel_top": QColor(255, 255, 255, 184), "panel_bottom": QColor(255, 255, 255, 112),
        "panel_border": QColor(60, 60, 67, 30),
        "panel_hover": QColor(255, 255, 255, 176),
        "panel_top_hover": QColor(255, 255, 255, 216), "panel_bottom_hover": QColor(255, 255, 255, 148),
        "panel_border_hover": QColor(60, 60, 67, 50),
        "panel_highlight": QColor(255, 255, 255, 244), "panel_shadow": QColor(60, 60, 67, 34),
        "panel_sheen": 70, "panel_gloss": 0,
        # 扁平端（折射强度 0%）：Win11 式纯白卡片 + 发丝描边 + 轻阴影，不参与透明度缩放
        "flat": QColor(255, 255, 255, 255), "flat_hover": QColor(246, 247, 249, 255),
        "flat_border": QColor(60, 60, 67, 26), "flat_top": QColor(255, 255, 255, 244),
        "thumb_bg": QColor(228, 230, 235, 230),
        "chip_bg": QColor(60, 60, 67, 16), "chip_border": QColor(60, 60, 67, 22),
        "topbar_bg": QColor(255, 255, 255, 170), "topbar_border": QColor(60, 60, 67, 26),
        "glass_top": QColor(255, 255, 255, 198), "glass_bottom": QColor(244, 245, 248, 168),
        "glass_hi": QColor(255, 255, 255, 210), "glass_line": QColor(60, 60, 67, 26),
        "tabs_bg": "rgba(118, 118, 128, 0.12)", "tabs_border": "rgba(60, 60, 67, 0.08)",
        "drop_bg": QColor(0, 122, 255, 24),
        "menu_bg": "rgba(250, 250, 252, 0.97)", "menu_hover": "rgba(0, 122, 255, 0.10)",
        "menu_border": "rgba(60, 60, 67, 0.14)",
        "input_bg": "#FFFFFF", "input_border": "rgba(60, 60, 67, 0.14)",
        "accent": "#007AFF", "accent2": "#007AFF", "accent_text": "#FFFFFF",
        "primary_from": "#339BFF", "primary_mid": "#0A84FF", "primary_to": "#0071E3",
        "primary_hover_from": "#4CA7FF", "primary_hover_mid": "#2290FF", "primary_hover_to": "#0C7AEF",
        "primary_pressed_from": "#2189F5", "primary_pressed_mid": "#0878EC", "primary_pressed_to": "#0062C9",
        "primary_border": "rgba(255, 255, 255, 0.22)", "primary_hover_border": "rgba(255, 255, 255, 0.34)",
        "primary_disabled_bg": "rgba(255, 255, 255, 0.62)", "primary_disabled_border": "rgba(60, 60, 67, 0.12)",
        "primary_disabled_fg": "#5F636B",
        "disabled_bg": "rgba(255, 255, 255, 0.56)", "disabled_border": "rgba(60, 60, 67, 0.10)",
        "disabled_fg": "#676971",
        "ok": "#248A3D", "warn": "#B25000", "danger": "#D70015",
        "auto_fg": "#1C7C46", "auto_bg": QColor(48, 209, 88, 26),
        "manual_fg": "#8A5A00", "manual_bg": QColor(255, 159, 10, 30),
        "upload_fg": "#0057B8", "upload_bg": QColor(0, 122, 255, 22),
        "uncat_bg": QColor(60, 60, 67, 8), "uncat_border": QColor(60, 60, 67, 44),
        "today": QColor(0, 122, 255, 36),
        "scroll_handle": "rgba(60, 60, 67, 0.26)",
        "btn_bg": "rgba(255, 255, 255, 0.62)", "btn_border": "rgba(60, 60, 67, 0.14)",
        "btn_hover": "rgba(255, 255, 255, 0.92)", "btn_hover_border": "rgba(60, 60, 67, 0.22)",
        "tab_active": "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(255, 255, 255, 0.98), stop:1 rgba(255, 255, 255, 0.80))",
        "tab_active_fg": "#1D1D1F",
        "tab_active_border": "rgba(60, 60, 67, 0.10)",
        "tab_fg": "rgba(60, 60, 67, 0.68)",
        "tab_hover_bg": "rgba(60, 60, 67, 0.06)", "tab_hover_fg": "#1D1D1F",
        "tab_active_from": QColor(255, 255, 255, 244), "tab_active_to": QColor(255, 255, 255, 196),
        "tab_active_border_c": QColor(60, 60, 67, 26),
        "tab_hover_c": QColor(60, 60, 67, 16),
        "tab_idle_fg": QColor(60, 60, 67, 160), "tab_hover_fg_c": QColor(29, 29, 31, 235),
        "tab_active_fg_c": QColor(29, 29, 31, 255),
        "qss_muted": "#5E6068", "qss_text": "#1D1D1F",
        "qss_row": "rgba(255, 255, 255, 0.55)",
        "qss_toast_bg": "rgba(250, 250, 252, 0.96)", "qss_toast_fg": "#1D1D1F",
        "qss_dialog_bg": "#F5F6F8",
    },
}


THEME = {"mode": "dark"}
# 外观偏好：transparency 0-55（越高越通透）、glow 0-100（背景光晕）、blur 0-100（顶栏毛玻璃柔化）、animations（页面/提示动效）
APPEARANCE = {"transparency": 18, "glow": 85, "blur": 60, "animations": True, "refraction": 100}
_PAL_CACHE: dict = {"key": None, "pal": None}
_GLASS_SCALE_KEYS = {
    "panel", "panel_top", "panel_bottom", "panel_hover", "panel_top_hover", "panel_bottom_hover",
    "panel_highlight", "panel_border", "panel_border_hover", "thumb_bg", "chip_bg", "chip_border",
    "topbar_bg", "glass_top", "glass_bottom", "glass_hi", "glass_line", "uncat_bg", "uncat_border",
    "auto_bg", "manual_bg", "upload_bg", "today", "drop_bg", "panel_shadow",
}


def P() -> dict:
    """返回当前主题的配色；透明度变化时按比例缩放玻璃面板的 alpha，并缓存结果。"""
    mode = THEME["mode"]
    tr = max(0.0, min(60.0, float(APPEARANCE.get("transparency", 0)))) / 100.0
    key = (mode, round(tr, 3))
    if _PAL_CACHE.get("key") == key and _PAL_CACHE.get("pal") is not None:
        return _PAL_CACHE["pal"]
    base = PALETTES[mode]
    factor = max(0.60, 1.0 - tr * 0.68 - (tr * tr) * 0.15)
    if abs(factor - 1.0) < 0.001:
        pal = dict(base)
    else:
        pal = {}
        for k, v in base.items():
            if isinstance(v, QColor) and k in _GLASS_SCALE_KEYS:
                q = QColor(v)
                q.setAlpha(max(0, min(255, int(round(q.alpha() * factor)))))
                pal[k] = q
            else:
                pal[k] = v
    _PAL_CACHE["key"] = key
    _PAL_CACHE["pal"] = pal
    return pal


def bezier_ease(x1: float, y1: float, x2: float, y2: float) -> QEasingCurve:
    """Apple 风格三次贝塞尔缓动，用于页面平移与窗口缩放。"""
    ec = QEasingCurve(QEasingCurve.BezierSpline)
    try:
        ec.addCubicBezierSegment(QPointF(x1, y1), QPointF(x2, y2), QPointF(1.0, 1.0))
    except Exception:
        ec = QEasingCurve(QEasingCurve.OutCubic)
    return ec


def draw_pix_fill(p: QPainter, pix: QPixmap, rect: QRectF, opacity: float = 1.0) -> None:
    if pix is None or pix.isNull() or opacity <= 0.001:
        return
    p.save()
    p.setOpacity(max(0.0, min(1.0, opacity)))
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    dpr = pix.devicePixelRatio() or 1.0
    p.drawPixmap(rect, pix, QRectF(0, 0, pix.width() / dpr, pix.height() / dpr))
    p.restore()


GRAIN_TILES: dict[str, QPixmap] = {}


def grain_tile(dark: bool) -> QPixmap:
    """一次性生成的低调胶片颗粒贴图，给液态玻璃增加细腻材质感。"""
    key = "dark" if dark else "light"
    cached = GRAIN_TILES.get(key)
    if cached is not None:
        return cached
    n = 128
    img = QImage(n, n, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    state = 20261221
    for y in range(n):
        for x in range(n):
            state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
            v = (state >> 16) & 0xFF
            if v < 42:
                if dark:
                    img.setPixelColor(x, y, QColor(255, 255, 255, 8 + (v % 10)))
                else:
                    img.setPixelColor(x, y, QColor(24, 46, 84, 5 + (v % 7)))
    pm = QPixmap.fromImage(img)
    GRAIN_TILES[key] = pm
    return pm


def resource_root() -> Path:
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        if (exe_dir / "rules.json").is_file() and (exe_dir / "packs").is_dir():
            return exe_dir
        return Path(getattr(sys, "_MEIPASS", exe_dir))
    return Path(__file__).resolve().parent.parent


# ============================ 液态玻璃材质 ============================
# 真实折射思路：窗口底是程序化渐变 + 环境光，主窗口把它缓存成整窗 QImage。
# 玻璃绘制时透过这块"玻璃"重新采样背景：中心轻微放大、边缘环带放大更多、
# 最外圈放大最强 —— 光线在玻璃边缘发生弯折，形成 Apple Liquid Glass 的
# 边缘透镜感；再叠加镜面高光、底部内反射与极轻色散边。全部是矢量/贴图采样，
# 不做逐像素 warp，单次绘制只有几次 drawImage，代价极低。


def _bg_image_for(widget: QWidget | None):
    """返回 (整窗背景图, widget 左上角在窗口坐标里的偏移)；不可用时返回 (None, None)。"""
    try:
        if widget is None:
            return None, None
        win = widget.window()
        if win is None or not hasattr(win, "_window_bg_image"):
            return None, None
        if getattr(win, "_ghost_active", False):
            return None, None
        if getattr(win, "_morph_from", None) is not None or getattr(win, "_morph_to", None) is not None:
            return None, None
        if win.width() <= 0 or win.height() <= 0:
            return None, None
        pt = widget.mapTo(win, QPoint(0, 0))
        img = win._window_bg_image(win.width(), win.height())
        if img is None or img.isNull():
            return None, None
        return img, pt
    except Exception:
        return None, None


def _lens_src(src: QRectF, mag: float) -> QRectF:
    """围绕中心收缩采样区域：等价于把背景透过透镜放大 mag 倍。"""
    dw = src.width() * (1.0 - 1.0 / mag) / 2.0
    dh = src.height() * (1.0 - 1.0 / mag) / 2.0
    return src.adjusted(dw, dh, -dw, -dh)


def _mix_color(a: QColor, b: QColor, t: float) -> QColor:
    """两色线性插值（含 alpha）：t=0 返回 a，t=1 返回 b。用于扁平↔液态材质连续变形。"""
    t = max(0.0, min(1.0, t))
    if t <= 0.0:
        return QColor(a)
    if t >= 1.0:
        return QColor(b)
    return QColor(
        int(round(a.red() + (b.red() - a.red()) * t)),
        int(round(a.green() + (b.green() - a.green()) * t)),
        int(round(a.blue() + (b.blue() - a.blue()) * t)),
        int(round(a.alpha() + (b.alpha() - a.alpha()) * t)),
    )


def paint_liquid_glass(
    p: QPainter,
    widget: QWidget | None,
    outer: QRectF,
    radius: float,
    pal: dict,
    dark: bool,
    *,
    tint: QColor | None = None,
    hover: bool = False,
    lite: bool = False,
    shadow: bool = True,
) -> None:
    """统一液态玻璃材质：悬浮阴影 + 折射背景 + 中性染色 + 镜面高光 + 色散边 + 底部内反射。

    lite=True 供卡片等高频绘制使用：保留中心/边缘两级折射，省掉最外圈与斜向光带。
    tint 不透明（alpha>200）时跳过折射采样，只保留边缘高光材质。
    """
    path = QPainterPath()
    path.addRoundedRect(outer, radius, radius)
    w, h = outer.width(), outer.height()
    # rf = 设置里的「液态折射强度」：0 完全扁平（Win11 式实色卡片 + 轻阴影），
    # 1 完整液态玻璃；折射 / 染色 / 高光 / 内反射 / 亮边 / 色散全部随 rf 连续插值
    rf = max(0.0, min(1.0, float(APPEARANCE.get("refraction", 100)) / 100.0))

    # 1) 悬浮阴影：扁平模式也保留轻阴影，液态模式略强，悬停轻轻抬升
    if shadow:
        p.setPen(Qt.NoPen)
        shadow_c = QColor(pal["panel_shadow"])
        lift = 1.22 if hover else 1.0
        s_scale = 0.62 + 0.38 * rf
        for dy, grow, scale in ((3.0 * lift, 1.2 * lift, 0.30), (1.6, 0.4, 0.46)):
            sp = QPainterPath()
            sr = outer.adjusted(-grow * 0.42, -grow * 0.12 + dy, grow * 0.42, grow * 0.55 + dy)
            sp.addRoundedRect(sr, radius + grow * 0.7, radius + grow * 0.7)
            sc = QColor(shadow_c)
            sc.setAlpha(int(shadow_c.alpha() * scale * s_scale))
            p.fillPath(sp, sc)

    # 2) 折射背景：中心透镜 + 边缘透镜环带；随强度降低淡出，为 0 时不采样背景（扁平不透明）
    dense_tint = tint is not None and tint.alpha() > 200
    bg, org = (None, None) if (dense_tint or rf <= 0.003) else _bg_image_for(widget)
    p.save()
    p.setClipPath(path)
    if bg is not None and w > 4.0 and h > 4.0:
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        src = QRectF(org.x() + outer.left(), org.y() + outer.top(), w, h)
        p.save()
        p.setOpacity(rf)
        if lite:
            # 边缘放大铺满，再用中心透镜盖住中间，只留一圈边缘折射
            bw = max(4.0, min(11.0, min(w, h) * 0.12))
            p.drawImage(QRectF(outer), bg, _lens_src(src, 1.0 + 0.12 * rf))
            inner = outer.adjusted(bw, bw, -bw, -bw)
            ip = QPainterPath()
            ip.addRoundedRect(inner, max(2.0, radius - bw), max(2.0, radius - bw))
            p.save()
            p.setClipPath(ip)
            p.drawImage(QRectF(inner), bg, _lens_src(src, 1.0 + 0.045 * rf))
            p.restore()
        else:
            bw = max(5.0, min(15.0, min(w, h) * 0.16))
            p.drawImage(QRectF(outer), bg, _lens_src(src, 1.0 + 0.14 * rf))
            inner = outer.adjusted(bw, bw, -bw, -bw)
            ip = QPainterPath()
            ip.addRoundedRect(inner, max(2.0, radius - bw), max(2.0, radius - bw))
            p.save()
            p.setClipPath(ip)
            p.drawImage(QRectF(inner), bg, _lens_src(src, 1.0 + 0.045 * rf))
            p.restore()
            # 最外圈 2.4px：折射最强 + 轻微提亮，形成有厚度的亮玻璃边
            rim = 2.4
            inner2 = outer.adjusted(rim, rim, -rim, -rim)
            ip2 = QPainterPath()
            ip2.addRoundedRect(inner2, max(1.5, radius - rim), max(1.5, radius - rim))
            ring = path.subtracted(ip2)
            p.save()
            p.setClipPath(ring)
            p.drawImage(QRectF(outer), bg, _lens_src(src, 1.0 + 0.20 * rf))
            p.fillRect(QRectF(outer), QColor(255, 255, 255, int((9 if dark else 20) * rf)))
            p.restore()
        p.restore()

    # 3) 本体染色：扁平实色 ↔ 玻璃渐变连续插值；为 0 时是 Win11 式不透明卡片
    if tint is not None:
        p.fillRect(QRectF(outer), tint)
    else:
        flat_c = pal["flat_hover"] if hover else pal["flat"]
        grad = QLinearGradient(outer.left(), outer.top(), outer.left(), outer.bottom())
        if hover:
            grad.setColorAt(0.0, _mix_color(flat_c, pal["panel_top_hover"], rf))
            grad.setColorAt(0.52, _mix_color(flat_c, pal["panel_hover"], rf))
            grad.setColorAt(1.0, _mix_color(flat_c, pal["panel_bottom_hover"], rf))
        else:
            grad.setColorAt(0.0, _mix_color(flat_c, pal["panel_top"], rf))
            grad.setColorAt(0.52, _mix_color(flat_c, pal["panel"], rf))
            grad.setColorAt(1.0, _mix_color(flat_c, pal["panel_bottom"], rf))
        p.fillPath(path, grad)

    # 4) 镜面高光：顶部漫反射 + 极淡斜向天光带；随强度缩放，扁平时完全没有
    hi_a = int((int(pal.get("panel_sheen", 16)) + (6 if hover else 0)) * rf)
    if hi_a > 0:
        top_h = max(8.0, h * (0.34 if lite else 0.42))
        sheen = QLinearGradient(outer.left(), outer.top(), outer.left(), outer.top() + top_h)
        sheen.setColorAt(0.0, QColor(255, 255, 255, hi_a))
        sheen.setColorAt(0.55, QColor(255, 255, 255, max(0, hi_a // 4)))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(QRectF(outer.left(), outer.top(), w, top_h), sheen)
    if not lite and rf > 0.003:
        diag = QLinearGradient(outer.topLeft(), QPointF(outer.left() + w * 0.55, outer.top() + h * 0.5))
        diag.setColorAt(0.0, QColor(255, 255, 255, int((9 if dark else 26) * rf)))
        diag.setColorAt(0.6, QColor(255, 255, 255, 0))
        p.fillRect(QRectF(outer), diag)

    # 5) 底部内反射：贴着底边内侧的渐亮薄带；随强度缩放，扁平时没有
    ref_a = int(((12 if dark else 46) + (4 if hover else 0)) * rf)
    if ref_a > 0:
        ref_h = max(3.0, min(7.0, h * 0.06))
        refl = QLinearGradient(0, outer.bottom() - ref_h, 0, outer.bottom())
        refl.setColorAt(0.0, QColor(255, 255, 255, 0))
        refl.setColorAt(1.0, QColor(255, 255, 255, ref_a))
        p.fillRect(QRectF(outer.left(), outer.bottom() - ref_h, w, ref_h), refl)
    p.restore()

    # 6) 发丝描边：扁平时是均匀细边（Win11 卡片感），液态时顶部略亮、底部略暗
    fb = pal["flat_border"]
    border_grad = QLinearGradient(0, outer.top(), 0, outer.bottom())
    top_border = _mix_color(fb, QColor(pal["panel_border_hover"] if hover else pal["panel_border"]), rf)
    top_border.setAlpha(min(255, top_border.alpha() + int((26 if not dark else 14) * rf)))
    bot_border = _mix_color(fb, QColor(pal["panel_border"]), rf)
    bot_border.setAlpha(max(0, bot_border.alpha() - int((4 if not dark else 6) * rf)))
    border_grad.setColorAt(0.0, top_border)
    border_grad.setColorAt(1.0, bot_border)
    p.setPen(QPen(QBrush(border_grad), 1.0))
    p.setBrush(Qt.NoBrush)
    p.drawPath(path)

    # 7) 顶部镜面亮边：中段最亮、两端渐隐；只在液态模式出现
    rim_a = int(((78 if dark else 205) + (20 if hover else 0)) * rf)
    if rim_a > 2:
        hi = QLinearGradient(outer.left(), 0, outer.right(), 0)
        hi.setColorAt(0.0, QColor(255, 255, 255, int(rim_a * 0.35)))
        hi.setColorAt(0.3, QColor(255, 255, 255, rim_a))
        hi.setColorAt(0.7, QColor(255, 255, 255, rim_a))
        hi.setColorAt(1.0, QColor(255, 255, 255, int(rim_a * 0.35)))
        p.setPen(QPen(QBrush(hi), 1.0))
        p.drawLine(
            QPointF(outer.left() + radius * 1.05, outer.top() + 1.0),
            QPointF(outer.right() - radius * 1.05, outer.top() + 1.0),
        )

    # 8) 极轻色散：左上暖色发丝边、右下冷色发丝边，只暗示"光穿过玻璃"，不霓虹
    if not lite and rf > 0.003:
        wg = QLinearGradient(outer.left(), 0, outer.left() + w * 0.5, 0)
        wg.setColorAt(0.0, QColor(255, 196, 120, int((15 if dark else 24) * rf)))
        wg.setColorAt(1.0, QColor(255, 196, 120, 0))
        p.setPen(QPen(QBrush(wg), 1.0))
        p.drawLine(
            QPointF(outer.left() + radius * 0.5, outer.top() + 2.0),
            QPointF(outer.left() + w * 0.5, outer.top() + 2.0),
        )
        cg = QLinearGradient(outer.right() - w * 0.5, 0, outer.right(), 0)
        cg.setColorAt(0.0, QColor(130, 185, 255, 0))
        cg.setColorAt(1.0, QColor(130, 185, 255, int((15 if dark else 26) * rf)))
        p.setPen(QPen(QBrush(cg), 1.0))
        p.drawLine(
            QPointF(outer.right() - w * 0.5, outer.bottom() - 2.0),
            QPointF(outer.right() - radius * 0.5, outer.bottom() - 2.0),
        )


def data_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".wallpaper-calendar"))
    path = base / "WallpaperCalendar"
    path.mkdir(parents=True, exist_ok=True)
    return path


def uploads_dir() -> Path:
    path = data_dir() / "uploads"
    path.mkdir(parents=True, exist_ok=True)
    return path


def font(px: int, bold: bool = False, weight: int | None = None) -> QFont:
    # 微软雅黑 UI 在 Windows 上只有 Regular / Bold 两档：500 会回退成细体，
    # 所以默认统一用 600（映射到 Bold），标题再用 700/800，保证中文不发虚。
    f = QFont("Microsoft YaHei UI")
    f.setPixelSize(px)
    f.setStyleStrategy(QFont.PreferAntialias)
    if weight is not None:
        f.setWeight(QFont.Weight(weight))
    elif bold:
        f.setWeight(QFont.Weight.Bold)
    else:
        f.setWeight(QFont.Weight.DemiBold)
    return f


def make_glyph(name: str, size: int = 20, color: str | None = None) -> QIcon:
    color = color or P()["icon"]
    ratio = 2
    pm = QPixmap(size * ratio, size * ratio)
    pm.setDevicePixelRatio(ratio)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    pen = QPen(QColor(color))
    pen.setWidthF(1.8)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    s = float(size)
    c = s / 2
    k20 = s / 20.0  # 以 20px 为基准画布，任意尺寸下视觉大小一致
    if name in ("minimize", "expand"):
        # 22 基准画布：两条斜向箭头中间留足空隙，缩小时向内收、放大时向外张
        k = s / 22.0

        def Lp(x1, y1, x2, y2):
            p.drawLine(QPointF(x1 * k, y1 * k), QPointF(x2 * k, y2 * k))

        if name == "minimize":
            Lp(2.8, 2.8, 8.0, 8.0)
            Lp(8.0, 8.0, 4.6, 8.0)
            Lp(8.0, 8.0, 8.0, 4.6)
            Lp(19.2, 19.2, 14.0, 14.0)
            Lp(14.0, 14.0, 17.4, 14.0)
            Lp(14.0, 14.0, 14.0, 17.4)
        else:
            Lp(8.0, 8.0, 2.8, 2.8)
            Lp(2.8, 2.8, 6.2, 2.8)
            Lp(2.8, 2.8, 2.8, 6.2)
            Lp(14.0, 14.0, 19.2, 19.2)
            Lp(19.2, 19.2, 15.8, 19.2)
            Lp(19.2, 19.2, 19.2, 15.8)
    elif name == "close":
        a, b = s * 0.25, s * 0.75
        p.drawLine(QPointF(a, a), QPointF(b, b))
        p.drawLine(QPointF(b, a), QPointF(a, b))
    elif name == "gamepad":
        body = QRectF(s * 0.13, s * 0.30, s * 0.74, s * 0.40)
        p.drawRoundedRect(body, s * 0.18, s * 0.18)
        p.drawLine(QPointF(s * 0.30, s * 0.43), QPointF(s * 0.30, s * 0.57))
        p.drawLine(QPointF(s * 0.23, s * 0.50), QPointF(s * 0.37, s * 0.50))
        p.drawPoint(QPointF(s * 0.66, s * 0.44))
        p.drawPoint(QPointF(s * 0.73, s * 0.54))
    elif name == "sun":
        p.drawEllipse(QPointF(c, c), 2.8 * k20, 2.8 * k20)
        for i in range(8):
            ang = i * math.pi / 4
            p.drawLine(
                QPointF(c + math.cos(ang) * 5.4 * k20, c + math.sin(ang) * 5.4 * k20),
                QPointF(c + math.cos(ang) * 7.6 * k20, c + math.sin(ang) * 7.6 * k20),
            )
    elif name == "moon":
        outer = QPainterPath()
        outer.addEllipse(QPointF(c, c), 6.2 * k20, 6.2 * k20)
        inner = QPainterPath()
        inner.addEllipse(QPointF(c + 3.0 * k20, c - 1.2 * k20), 5.3 * k20, 5.3 * k20)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        p.drawPath(outer.subtracted(inner))
    elif name == "upload":
        p.drawLine(QPointF(c, 12.4 * k20), QPointF(c, 4.2 * k20))
        p.drawLine(QPointF(c, 4.2 * k20), QPointF(c - 3.4 * k20, 7.6 * k20))
        p.drawLine(QPointF(c, 4.2 * k20), QPointF(c + 3.4 * k20, 7.6 * k20))
        p.drawLine(QPointF(4.0 * k20, 13.2 * k20), QPointF(4.0 * k20, 15.6 * k20))
        p.drawLine(QPointF(4.0 * k20, 15.6 * k20), QPointF(s - 4.0 * k20, 15.6 * k20))
        p.drawLine(QPointF(s - 4.0 * k20, 15.6 * k20), QPointF(s - 4.0 * k20, 13.2 * k20))
    elif name == "refresh":
        p.drawArc(QRectF(4.2 * k20, 4.2 * k20, s - 8.4 * k20, s - 8.4 * k20), 40 * 16, 270 * 16)
        p.drawLine(QPointF(s - 6.0 * k20, 4.6 * k20), QPointF(s - 8.0 * k20, 8.2 * k20))
        p.drawLine(QPointF(s - 6.0 * k20, 4.6 * k20), QPointF(s - 10.0 * k20, 4.2 * k20))
    elif name == "shuffle":
        # 随机交换：两条交叉路径 + 右端箭头，统一 1.8 线宽圆头
        def L(x1, y1, x2, y2):
            p.drawLine(QPointF(x1 * k20, y1 * k20), QPointF(x2 * k20, y2 * k20))

        L(3.0, 7.0, 6.5, 7.0)
        L(6.5, 7.0, 13.5, 13.0)
        L(13.5, 13.0, 17.0, 13.0)
        L(14.6, 10.8, 17.0, 13.0)
        L(17.0, 13.0, 14.6, 15.2)
        L(3.0, 13.0, 6.5, 13.0)
        L(6.5, 13.0, 8.6, 11.2)
        L(11.4, 8.8, 13.5, 7.0)
        L(13.5, 7.0, 17.0, 7.0)
        L(14.6, 4.8, 17.0, 7.0)
        L(17.0, 7.0, 14.6, 9.2)
    elif name == "delete":
        p.drawLine(QPointF(5 * k20, 7 * k20), QPointF(s - 5 * k20, 7 * k20))
        p.drawLine(QPointF(7.4 * k20, 7 * k20), QPointF(8.0 * k20, s - 5 * k20))
        p.drawLine(QPointF(s - 7.4 * k20, 7 * k20), QPointF(s - 8.0 * k20, s - 5 * k20))
        p.drawLine(QPointF(8.0 * k20, s - 5 * k20), QPointF(s - 8.0 * k20, s - 5 * k20))
        p.drawLine(QPointF(8.2 * k20, 4.6 * k20), QPointF(s - 8.2 * k20, 4.6 * k20))
        p.drawLine(QPointF(c - 1.6 * k20, 4.6 * k20), QPointF(c - 1.6 * k20, 3.4 * k20))
        p.drawLine(QPointF(c + 1.6 * k20, 4.6 * k20), QPointF(c + 1.6 * k20, 3.4 * k20))
        p.drawLine(QPointF(c - 1.6 * k20, 3.4 * k20), QPointF(c + 1.6 * k20, 3.4 * k20))
    elif name == "search":
        p.drawEllipse(QPointF(s * 0.43, s * 0.43), s * 0.25, s * 0.25)
        p.drawLine(QPointF(s * 0.61, s * 0.61), QPointF(s * 0.84, s * 0.84))
    elif name == "settings":
        # 简洁线性齿轮：中心孔 + 圆环 + 8 个圆头齿
        p.drawEllipse(QPointF(c, c), s * 0.11, s * 0.11)
        p.drawEllipse(QPointF(c, c), s * 0.27, s * 0.27)
        for i in range(8):
            ang = i * math.pi / 4 + math.pi / 8
            p.drawLine(
                QPointF(c + math.cos(ang) * s * 0.29, c + math.sin(ang) * s * 0.29),
                QPointF(c + math.cos(ang) * s * 0.41, c + math.sin(ang) * s * 0.41),
            )
    p.end()
    return QIcon(pm)


def logo_pixmap(size: int = 34) -> QPixmap:
    ratio = 2
    pm = QPixmap(size * ratio, size * ratio)
    pm.setDevicePixelRatio(ratio)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    rect = QRectF(0.5, 0.5, size - 1, size - 1)
    path = QPainterPath()
    path.addRoundedRect(rect, size * 0.26, size * 0.26)
    grad = QLinearGradient(0, 0, 0, size)
    grad.setColorAt(0.0, QColor("#4FA8FF"))
    grad.setColorAt(0.55, QColor("#1681F2"))
    grad.setColorAt(1.0, QColor("#0A68DA"))
    p.fillPath(path, grad)
    p.save()
    p.setClipPath(path)
    # 极轻的顶部柔和过渡（不做镜面反光，避免千禧年高光感）
    soft = QLinearGradient(0, 0, 0, size * 0.45)
    soft.setColorAt(0, QColor(255, 255, 255, 34))
    soft.setColorAt(1, QColor(255, 255, 255, 0))
    p.fillRect(QRectF(0, 0, size, size * 0.45), soft)
    p.restore()
    # calendar glyph
    body = QRectF(size * 0.24, size * 0.30, size * 0.52, size * 0.46)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 246))
    p.drawRoundedRect(body, size * 0.10, size * 0.10)
    p.setBrush(QColor(224, 240, 255, 255))
    p.drawRoundedRect(QRectF(body.left(), body.top(), body.width(), body.height() * 0.30), size * 0.085, size * 0.085)
    p.setBrush(QColor(255, 255, 255, 255))
    for x in (body.left() + body.width() * 0.30, body.left() + body.width() * 0.70):
        p.drawRoundedRect(QRectF(x - size * 0.032, body.top() - size * 0.06, size * 0.064, size * 0.14), size * 0.03, size * 0.03)
    p.setBrush(QColor(25, 132, 255))
    for row in range(2):
        for col in range(3):
            cx = body.left() + body.width() * (0.24 + col * 0.26)
            cy = body.top() + body.height() * (0.56 + row * 0.26)
            p.drawEllipse(QPointF(cx, cy), size * 0.032, size * 0.032)
    p.end()
    return pm


def app_icon() -> QIcon:
    icon_path = resource_root() / "assets" / "app.ico"
    if icon_path.is_file():
        return QIcon(str(icon_path))
    return QIcon(logo_pixmap(64))


def pill_style(primary: bool = False) -> str:
    c = P()
    if primary:
        return (
            f"QPushButton {{ color: {c['accent_text']}; background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 {c['primary_from']}, stop:0.52 {c['primary_mid']}, stop:1 {c['primary_to']}); "
            f"border: 1px solid {c['primary_border']}; border-radius: 16px; padding: 0 16px; "
            "font-size: 12.5px; font-weight: 700; } "
            f"QPushButton:hover {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 {c['primary_hover_from']}, stop:0.52 {c['primary_hover_mid']}, stop:1 {c['primary_hover_to']}); "
            f"border-color: {c['primary_hover_border']}; }} "
            f"QPushButton:pressed {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 {c['primary_pressed_from']}, stop:0.52 {c['primary_pressed_mid']}, stop:1 {c['primary_pressed_to']}); }} "
            f"QPushButton:disabled {{ color: {c['primary_disabled_fg']}; background: {c['primary_disabled_bg']}; "
            f"border: 1px solid {c['primary_disabled_border']}; }}"
        )
    return (
        f"QPushButton {{ color: {c['qss_text']}; background: {c['btn_bg']}; border: 1px solid {c['btn_border']};"
        " border-radius: 16px; padding: 0 16px; font-size: 12.5px; font-weight: 700; } "
        f"QPushButton:hover {{ background: {c['btn_hover']}; border-color: {c['btn_hover_border']}; }} "
        f"QPushButton:disabled {{ color: {c['disabled_fg']}; background: {c['disabled_bg']}; border: 1px solid {c['disabled_border']}; }}"
    )


def scrollbar_gradient(dark: bool, hover: bool = False) -> str:
    """圆柱形滚动条滑块：横向亮芯渐变 + 全圆角，看起来像一根磨砂小圆棍。"""
    if dark:
        a0, a1, a2 = (20, 44, 72) if not hover else (34, 68, 108)
        rgb = "235, 235, 245"
    else:
        a0, a1, a2 = (36, 66, 104) if not hover else (56, 92, 138)
        rgb = "60, 60, 67"
    return (
        "qlineargradient(x1:0, y1:0, x2:1, y2:0, "
        f"stop:0 rgba({rgb}, {a0}), stop:0.26 rgba({rgb}, {a1}), "
        f"stop:0.5 rgba({rgb}, {a2}), stop:0.74 rgba({rgb}, {a1}), "
        f"stop:1 rgba({rgb}, {a0}))"
    )


def app_qss() -> str:
    c = P()
    dark = THEME["mode"] == "dark"
    sb_handle = scrollbar_gradient(dark, False)
    sb_handle_hover = scrollbar_gradient(dark, True)
    return f"""
    * {{ font-family: "Microsoft YaHei UI", "Segoe UI", "PingFang SC", sans-serif; }}
    QLabel {{ color: {c['qss_text']}; background: transparent; font-weight: 600; }}
    QLabel[role="muted"] {{ color: {c['qss_muted']}; font-weight: 600; }}
    QLabel[role="faint"] {{ color: {c['faint']}; font-weight: 600; }}
    QLabel[role="kicker"] {{ color: {c['faint']}; font-size: 10px; font-weight: 700; letter-spacing: 1.8px; }}
    QLabel[role="title"] {{ color: {c['qss_text']}; font-size: 27px; font-weight: 800; }}
    QLabel[role="pageTitle"] {{ color: {c['qss_text']}; font-size: 25px; font-weight: 800; }}
    QLabel[role="groupTitle"] {{ color: {c['qss_text']}; font-size: 15.5px; font-weight: 700; }}
    QLabel[role="statLabel"] {{ color: {c['qss_muted']}; font-size: 11px; font-weight: 600; letter-spacing: 0.3px; }}
    QLabel[role="statValue"] {{ color: {c['qss_text']}; font-size: 26px; font-weight: 800; }}
    QLabel[role="count"] {{ color: {c['qss_muted']}; font-size: 11px; font-weight: 600; background: {c['chip_bg'].name(QColor.HexArgb)}; border-radius: 10px; padding: 3px 10px; }}
    QPushButton {{ color: {c['qss_text']}; background: {c['btn_bg']}; border: 1px solid {c['btn_border']}; border-radius: 16px; padding: 7px 14px; font-size: 12.5px; font-weight: 600; }}
    QPushButton:hover {{ background: {c['btn_hover']}; border-color: {c['btn_hover_border']}; }}
    QPushButton:pressed {{ background: {c['btn_hover']}; padding-top: 8px; padding-bottom: 6px; }}
    QPushButton:disabled {{ color: {c['disabled_fg']}; background: {c['disabled_bg']}; border: 1px solid {c['disabled_border']}; }}
    QPushButton#primaryBtn {{ color: {c['accent_text']}; background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {c['primary_from']}, stop:0.52 {c['primary_mid']}, stop:1 {c['primary_to']}); border: 1px solid {c['primary_border']}; border-radius: 16px; padding: 0 16px; font-size: 12.5px; font-weight: 700; }}
    QPushButton#primaryBtn:hover {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {c['primary_hover_from']}, stop:0.52 {c['primary_hover_mid']}, stop:1 {c['primary_hover_to']}); border-color: {c['primary_hover_border']}; }}
    QPushButton#primaryBtn:pressed {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {c['primary_pressed_from']}, stop:0.52 {c['primary_pressed_mid']}, stop:1 {c['primary_pressed_to']}); }}
    QPushButton#primaryBtn:disabled {{ color: {c['primary_disabled_fg']}; background: {c['primary_disabled_bg']}; border: 1px solid {c['primary_disabled_border']}; }}
    QPushButton#ghostBtn {{ color: {c['qss_text']}; background: {c['btn_bg']}; border: 1px solid {c['btn_border']}; border-radius: 16px; padding: 0 15px; font-size: 12.5px; font-weight: 600; }}
    QPushButton#ghostBtn:hover {{ background: {c['btn_hover']}; border-color: {c['btn_hover_border']}; }}
    QPushButton#ghostBtn:disabled {{ color: {c['disabled_fg']}; background: {c['disabled_bg']}; border: 1px solid {c['disabled_border']}; }}
    QPushButton#searchClearBtn {{ color: {c['accent']}; background: transparent; border: 0; padding: 4px 8px; font-size: 12.5px; font-weight: 600; }}
    QPushButton#searchClearBtn:hover {{ color: {c['accent2']}; background: transparent; }}
    QPushButton#searchClearBtn:pressed {{ color: {c['accent']}; background: transparent; }}
    QPushButton#iconBtn {{ background: {c['btn_bg']}; border: 1px solid {c['btn_border']}; border-radius: 17px; padding: 0; }}
    QPushButton#iconBtn:hover {{ background: {c['btn_hover']}; border-color: {c['btn_hover_border']}; }}
    QPushButton#closeBtn {{ background: {c['btn_bg']}; border: 1px solid {c['btn_border']}; border-radius: 17px; padding: 0; }}
    QPushButton#closeBtn:hover {{ background: rgba(255, 69, 58, 0.90); border-color: rgba(255, 130, 122, 0.70); }}
    QPushButton#tabBtn {{ color: {c['tab_fg']}; background: transparent; border: 1px solid transparent; border-radius: 14px; padding: 5px 15px; font-size: 12px; font-weight: 600; }}
    QPushButton#tabBtn:hover {{ color: {c['qss_text']}; background: {c['tab_hover_bg']}; }}
    QPushButton#tabBtn:checked {{ color: {c['tab_active_fg']}; background: {c['tab_active']}; border: 1px solid {c.get('tab_active_border', 'rgba(255,255,255,0.4)')}; }}
    QPushButton#miniBtn {{ padding: 6px 10px; font-size: 11px; font-weight: 600; border-radius: 14px; }}
    QScrollArea {{ background: transparent; border: 0; }}
    QScrollBar:vertical {{ background: transparent; width: 13px; margin: 4px 2px; }}
    QScrollBar::handle:vertical {{ border: 0; border-radius: 5px; min-height: 42px; background: {sb_handle}; }}
    QScrollBar::handle:vertical:hover {{ background: {sb_handle_hover}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
    QPushButton#iconBtn:checked {{ background: {c['tab_active']}; border-color: {c['tab_active_border']}; }}
    QPushButton#linkBtn {{ background: transparent; border: 0; color: {c['accent']}; padding: 3px 7px; border-radius: 9px; font-size: 11.5px; font-weight: 600; }}
    QPushButton#linkBtn:hover {{ background: {c['btn_bg']}; }}
    QPushButton#segBtn {{ color: {c['tab_fg']}; background: {c['btn_bg']}; border: 1px solid {c['btn_border']}; border-radius: 12px; padding: 5px 15px; font-size: 12px; font-weight: 600; }}
    QPushButton#segBtn:hover {{ background: {c['btn_hover']}; color: {c['qss_text']}; }}
    QPushButton#segBtn:checked {{ color: {c['accent_text']}; background: {c['accent']}; border-color: transparent; }}
    QPushButton#onboardApplyBtn {{ color: {c['accent_text']}; background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {c['primary_from']}, stop:0.52 {c['primary_mid']}, stop:1 {c['primary_to']}); border: 1px solid {c['primary_border']}; border-radius: 24px; padding: 0 30px; font-size: 15.5px; font-weight: 800; }}
    QPushButton#onboardApplyBtn:hover {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {c['primary_hover_from']}, stop:0.52 {c['primary_hover_mid']}, stop:1 {c['primary_hover_to']}); border-color: {c['primary_hover_border']}; }}
    QPushButton#onboardApplyBtn:pressed {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {c['primary_pressed_from']}, stop:0.52 {c['primary_pressed_mid']}, stop:1 {c['primary_pressed_to']}); padding-top: 2px; }}
    QPushButton#onboardApplyBtn:disabled {{ color: {c['primary_disabled_fg']}; background: {c['primary_disabled_bg']}; border: 1px solid {c['primary_disabled_border']}; }}
    QPushButton#libApplyBtn {{ color: {c['accent_text']}; background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {c['primary_from']}, stop:0.52 {c['primary_mid']}, stop:1 {c['primary_to']}); border: 1px solid {c['primary_border']}; border-radius: 20px; padding: 0 24px; font-size: 14px; font-weight: 800; }}
    QPushButton#libApplyBtn:hover {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {c['primary_hover_from']}, stop:0.52 {c['primary_hover_mid']}, stop:1 {c['primary_hover_to']}); border-color: {c['primary_hover_border']}; }}
    QPushButton#libApplyBtn:pressed {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {c['primary_pressed_from']}, stop:0.52 {c['primary_pressed_mid']}, stop:1 {c['primary_pressed_to']}); padding-top: 2px; }}
    QPushButton#onboardSkipBtn {{ color: {c['qss_muted']}; background: transparent; border: 0; padding: 6px 10px; border-radius: 14px; font-size: 12.5px; font-weight: 600; }}
    QPushButton#onboardSkipBtn:hover {{ color: {c['qss_text']}; background: {c['btn_bg']}; }}
    QLabel#onboardTitle {{ color: {c['qss_text']}; font-size: 34px; font-weight: 800; }}
    QLabel#onboardSub {{ color: {c['qss_muted']}; font-size: 13.5px; font-weight: 600; }}
    QLineEdit#setInput {{ color: {c['qss_text']}; background: {c['btn_bg']}; border: 1px solid {c['btn_border']}; border-radius: 13px; padding: 0 11px; font-size: 12px; font-weight: 600; selection-background-color: {c['accent']}; selection-color: #FFFFFF; }}
    QLineEdit#setInput:focus {{ border-color: {c['accent']}; background: {c['btn_hover']}; }}
    QLineEdit#setInput:disabled {{ color: {c['disabled_fg']}; background: {c['disabled_bg']}; border-color: {c['disabled_border']}; }}
    QSlider {{ background: transparent; }}
    QSlider::groove:horizontal {{ height: 4px; background: {c['btn_bg']}; border-radius: 2px; }}
    QSlider::sub-page:horizontal {{ background: {c['accent']}; border-radius: 2px; }}
    QSlider::handle:horizontal {{ width: 14px; height: 14px; margin: -6px 0; border-radius: 7px; background: #FFFFFF; border: 1px solid rgba(0, 0, 0, 0.14); }}
    QSlider::handle:horizontal:hover {{ background: #F4F8FF; }}
    QMenu {{ background: {c['menu_bg']}; color: {c['qss_text']}; border: 1px solid {c['menu_border']}; border-radius: 14px; padding: 7px; font-size: 12.5px; font-weight: 600; }}
    QMenu::item {{ padding: 7px 22px 7px 14px; border-radius: 9px; font-size: 12.5px; font-weight: 600; }}
    QMenu::item:selected {{ background: {c['menu_hover']}; }}
    QMenu::item:disabled {{ color: {c['disabled_fg']}; }}
    QMenu::separator {{ height: 1px; background: {c['panel_border'].name(QColor.HexArgb)}; margin: 5px 8px; }}
    QDialog {{ background: {c['qss_dialog_bg']}; }}
    QToolTip {{ background: {c['qss_toast_bg']}; color: {c['qss_toast_fg']}; border: 1px solid {c['menu_border']}; padding: 5px 8px; font-size: 12px; font-weight: 600; }}
    """


def styled_menu(parent: QWidget) -> QMenu:
    """统一风格的圆角半透明右键菜单。"""
    menu = QMenu(parent)
    menu.setAttribute(Qt.WA_TranslucentBackground, True)
    menu.setWindowFlags(menu.windowFlags() | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
    menu.setStyleSheet(app_qss())
    return menu


@dataclass
class CardItem:
    id: str
    title: str
    type: str = "image"
    tags: list[str] = field(default_factory=list)
    initial: str = UNCATEGORIZED_ID
    file: Path | None = None
    upload: bool = False
    source: str = "packs"
    size: int = 0
    # 真实 Wallpaper Engine 关联：已安装的工坊项目才有 we_entry
    we_entry: Path | None = None
    workshop_id: str = ""
    online: bool = False
    subscriptions: int = 0


CAT_LIST = [
    {"id": c.id, "title": c.title, "desc": c.description, "accent": c.accent}
    for c in CATEGORIES
] + [
    {
        "id": UNCATEGORIZED_ID,
        "title": UNCATEGORIZED_TITLE,
        "desc": "名字里没有命中关键词，点右键归类，或直接拖到上面的分组。",
        "accent": "#9B8B7A",
    }
]
CAT_BY_ID = {c["id"]: c for c in CAT_LIST}
VALID_CATS = set(CAT_BY_ID)
AC_CACHE: dict[str, QColor] = {}
THUMB_CACHE: dict[str, QPixmap] = {}
VIDEO_THUMBS: dict[str, QPixmap] = {}


def accent_of(cat_id: str) -> QColor:
    if cat_id not in AC_CACHE:
        AC_CACHE[cat_id] = QColor(CAT_BY_ID.get(cat_id, {}).get("accent", "#6E8BB0"))
    return AC_CACHE[cat_id]


def format_bytes(size: int) -> str:
    n = float(size or 0)
    if n < 1024:
        return f"{int(n)} B"
    if n < 1048576:
        return f"{n / 1024:.1f} KB"
    if n < 1073741824:
        return f"{n / 1048576:.1f} MB"
    return f"{n / 1073741824:.2f} GB"


def type_label(kind: str) -> str:
    return {"image": "图片", "video": "视频", "scene": "场景", "web": "网页", "application": "应用"}.get(kind, kind or "壁纸")


def format_subscriptions(n: int) -> str:
    n = int(n or 0)
    if n >= 10000:
        return f"{n / 10000:.1f} 万订阅"
    return f"{n} 订阅"


def meta_text(item: CardItem) -> str:
    if item.upload:
        return f"本地{'视频' if item.type == 'video' else '图片'} · {format_bytes(item.size)}"
    if item.online:
        return f"工坊推荐 · 未订阅 · {format_subscriptions(item.subscriptions)}"
    if item.source == "workshop":
        tags = " / ".join(item.tags[:2]) if item.tags else "未标注"
        return f"创意工坊 · {tags}"
    return f"内置壁纸包 · {item.tags[0] if item.tags else '示例'}"


def extract_video_thumb(path: Path) -> QPixmap:
    if QMediaPlayer is None or QVideoSink is None:
        return QPixmap()
    try:
        player = QMediaPlayer()
        sink = QVideoSink()
        player.setVideoSink(sink)
        loop = QEventLoop()
        state: dict[str, object] = {"img": None}

        def on_frame(frame) -> None:
            if frame.isValid():
                img = frame.toImage()
                if not img.isNull():
                    state["img"] = img
                    loop.quit()

        sink.videoFrameChanged.connect(on_frame)
        player.setSource(QUrl.fromLocalFile(str(path)))
        player.play()
        QTimer.singleShot(4500, loop.quit)
        loop.exec()
        player.stop()
        player.deleteLater()
        if state["img"] is not None:
            return QPixmap.fromImage(state["img"])  # type: ignore[arg-type]
    except Exception:
        pass
    return QPixmap()


def cache_video_thumb(path: Path) -> QPixmap:
    key = str(Path(path).resolve())
    if key in VIDEO_THUMBS:
        return VIDEO_THUMBS[key]
    pix = extract_video_thumb(Path(path))
    if not pix.isNull():
        if len(VIDEO_THUMBS) > 24:
            VIDEO_THUMBS.clear()
        VIDEO_THUMBS[key] = pix
    return pix


def load_thumb(item: CardItem, w: int = 432, h: int = 230) -> QPixmap:
    key = f"{item.id}|{w}x{h}|{item.file}"
    if key in THUMB_CACHE:
        return THUMB_CACHE[key]
    pix = QPixmap()
    if item.file and Path(item.file).is_file():
        if Path(item.file).suffix.lower() in VIDEO_EXTS:
            # 只读预热好的视频首帧，绝不在 paint 事件里启动播放器
            pix = VIDEO_THUMBS.get(str(Path(item.file).resolve()), QPixmap())
        else:
            pix = QPixmap(str(item.file))
    if not pix.isNull():
        scaled = pix.scaled(w, h, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        x = max(0, (scaled.width() - w) // 2)
        y = max(0, (scaled.height() - h) // 2)
        pix = scaled.copy(x, y, min(w, scaled.width()), min(h, scaled.height()))
    else:
        pix = QPixmap()
    if len(THUMB_CACHE) > 260:
        THUMB_CACHE.clear()
    THUMB_CACHE[key] = pix
    return pix

class CylinderScrollBar(QScrollBar):
    """扁平滚动条：细圆角滑块 + 轻阴影，无圆柱磨砂造型。
    空闲时自动淡出隐藏；滚动 / 拖拽 / 悬停时淡入显示。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(Qt.Vertical, parent)
        self.setFixedWidth(14)
        self.setAttribute(Qt.WA_Hover, True)
        self.setCursor(Qt.PointingHandCursor)
        self._fade = 0.0
        self._fade_target = 0.0
        self._fade_timer = QTimer(self)
        self._fade_timer.setInterval(24)
        self._fade_timer.timeout.connect(self._fade_tick)
        self._idle_timer = QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.setInterval(900)
        self._idle_timer.timeout.connect(self._idle_hide)
        self.valueChanged.connect(self._wake)
        self.rangeChanged.connect(self._wake)
        self.sliderPressed.connect(self._wake)
        self.sliderReleased.connect(self._schedule_hide)

    # ---- 显示 / 隐藏状态机 ----
    def _wake(self, *args) -> None:
        self._idle_timer.stop()
        self._fade_target = 1.0
        if not self._fade_timer.isActive():
            self._fade_timer.start()
        self._idle_timer.start()
        self.update()

    def _schedule_hide(self) -> None:
        self._idle_timer.start()

    def _idle_hide(self) -> None:
        if self.isSliderDown() or self.underMouse():
            self._idle_timer.start()
            return
        self._fade_target = 0.0
        if not self._fade_timer.isActive():
            self._fade_timer.start()

    def _fade_tick(self) -> None:
        step = 0.14
        if self._fade < self._fade_target:
            self._fade = min(self._fade_target, self._fade + step)
        elif self._fade > self._fade_target:
            self._fade = max(self._fade_target, self._fade - step)
        if abs(self._fade - self._fade_target) < 0.001:
            self._fade = self._fade_target
            self._fade_timer.stop()
        self.update()

    def enterEvent(self, event) -> None:
        self._wake()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._schedule_hide()
        super().leaveEvent(event)

    def wheelEvent(self, event) -> None:
        self._wake()
        super().wheelEvent(event)

    def paintEvent(self, event) -> None:
        if self.maximum() <= self.minimum():
            return
        if self._fade <= 0.01:
            return
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        st = self.style()
        handle = st.subControlRect(QStyle.CC_ScrollBar, opt, QStyle.SC_ScrollBarSlider, self)
        if handle.height() <= 0 or handle.width() <= 0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setOpacity(max(0.0, min(1.0, self._fade)))
        dark = THEME["mode"] == "dark"
        hover = self.underMouse() or self.isSliderDown()
        # 扁平细滑块：两侧留白更多，圆头胶囊，无渐变无白边
        r = QRectF(handle).adjusted(4.0, 2.0, -4.0, -2.0)
        radius = r.width() / 2.0
        # 轻阴影：贴底一层极淡投影，让滑块有一点点浮起
        p.setPen(Qt.NoPen)
        sh = QColor(0, 0, 0, 30 if dark else 36)
        p.setBrush(sh)
        p.drawRoundedRect(r.adjusted(-0.4, 0.6, 0.4, 1.2), radius, radius)
        # 滑块本体：单色半透明，悬停 / 拖拽时略提亮
        if dark:
            col = QColor(255, 255, 255, 132 if hover else 96)
        else:
            col = QColor(60, 60, 67, 120 if hover else 88)
        p.setBrush(col)
        p.drawRoundedRect(r, radius, radius)
        p.end()


def style_transparent_scroll(scroll: QScrollArea, host: QWidget) -> None:
    # 必须用 objectName 限定透明背景：裸写 "background: transparent;" 会级联到
    # 整个页面后代控件，把主按钮的渐变背景一起抹掉（上传壁纸黑字看不清的根因）。
    scroll.setObjectName("pageScroll")
    host.setObjectName("scrollHost")
    viewport = scroll.viewport()
    viewport.setObjectName("scrollViewport")
    sb = scroll.verticalScrollBar()
    if not isinstance(sb, CylinderScrollBar):
        sb = CylinderScrollBar(scroll)
        scroll.setVerticalScrollBar(sb)
    sb.setFixedWidth(14)
    sb.setStyleSheet(
        "QScrollBar:vertical { background: transparent; border: 0; width: 14px; margin: %dpx 3px 24px 0px; } "
        "QScrollBar::handle:vertical { background: transparent; border: 0; min-height: 46px; } "
        "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; background: transparent; } "
        "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
        % (TOPBAR_H + 12)
    )
    viewport.setAutoFillBackground(False)
    scroll.setAttribute(Qt.WA_TranslucentBackground, True)
    host.setAutoFillBackground(False)
    host.setAttribute(Qt.WA_TranslucentBackground, True)
    scroll.setStyleSheet("QScrollArea#pageScroll { background: transparent; border: 0; }")
    viewport.setStyleSheet("QWidget#scrollViewport { background: transparent; }")
    host.setStyleSheet("QWidget#scrollHost { background: transparent; }")
    sb.update()


class GlassFrame(QFrame):
    def __init__(self, radius: int = 22, tint: QColor | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.radius = radius
        self.tint = tint
        self.setAttribute(Qt.WA_TranslucentBackground, True)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        pal = P()
        dark = THEME["mode"] == "dark"
        w, h = float(self.width()), float(self.height())
        outer = QRectF(0.75, 0.75, max(1.0, w - 1.5), max(1.0, h - 2.6))
        radius = min(float(self.radius), outer.height() / 2.0, outer.width() / 2.0)
        paint_liquid_glass(p, self, outer, radius, pal, dark, tint=self.tint)


class ToastIcon(QWidget):
    """顶部完成提示的前置状态图标：完成 / 提醒 / 进行中。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.kind = "ok"
        self.setFixedSize(22, 22)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def set_kind(self, kind: str) -> None:
        self.kind = kind if kind in ("ok", "warn", "info") else "info"
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        pal = P()
        dark = THEME["mode"] == "dark"
        if self.kind == "ok":
            col = QColor("#30D158" if dark else "#248A3D")
        elif self.kind == "warn":
            col = QColor("#FF9F0A" if dark else "#B25000")
        else:
            col = QColor("#0A84FF" if dark else "#007AFF")
        r = QRectF(1, 1, 20, 20)
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        p.drawEllipse(r)
        pen = QPen(QColor(255, 255, 255, 250))
        pen.setWidthF(2.0)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        if self.kind == "ok":
            p.drawLine(QPointF(6.4, 11.2), QPointF(9.6, 14.3))
            p.drawLine(QPointF(9.6, 14.3), QPointF(15.6, 7.8))
        elif self.kind == "warn":
            p.drawLine(QPointF(11.0, 5.8), QPointF(11.0, 12.4))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 250))
            p.drawEllipse(QPointF(11.0, 15.8), 1.15, 1.15)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 250))
            p.drawEllipse(QPointF(11.0, 6.6), 1.2, 1.2)
            p.setPen(pen)
            p.drawLine(QPointF(11.0, 10.0), QPointF(11.0, 15.6))
        p.end()


class StatCard(GlassFrame):
    def __init__(self, title: str, parent: QWidget | None = None):
        super().__init__(22, parent=parent)
        self.setMinimumHeight(72)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 11, 16, 10)
        lay.setSpacing(1)
        self.label = QLabel(title)
        self.label.setProperty("role", "statLabel")
        self.value = QLabel("0")
        self.value.setProperty("role", "statValue")
        self._value_full = "0"
        lay.addWidget(self.label)
        lay.addWidget(self.value)

    def set_value(self, value: int | str) -> None:
        self._value_full = str(value)
        self._elide_value()

    def _elide_value(self) -> None:
        # 数值可能是长壁纸标题：按当前宽度省略，避免撑破玻璃卡
        try:
            self.value.ensurePolished()
            fm = QFontMetrics(self.value.font())
            w = max(40, self.value.width())
            self.value.setText(fm.elidedText(self._value_full, Qt.ElideRight, w))
        except Exception:
            self.value.setText(self._value_full)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._elide_value()


class ThumbWidget(QWidget):
    def __init__(self, path: Path | None = None, radius: int = 14, parent: QWidget | None = None):
        super().__init__(parent)
        self.path = path
        self.radius = radius
        self.pix = QPixmap()
        self.kind = "image"
        if path and Path(path).is_file():
            self.pix = QPixmap(str(path))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, self.radius, self.radius)
        p.save()
        p.setClipPath(path)
        if not self.pix.isNull():
            scaled = self.pix.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            p.drawPixmap(x, y, scaled)
        else:
            grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            grad.setColorAt(0, QColor("#3A3D45") if THEME["mode"] == "dark" else QColor("#C9CED6"))
            grad.setColorAt(1, QColor("#23252B") if THEME["mode"] == "dark" else QColor("#E2E5EA"))
            p.fillRect(rect, grad)
        p.restore()
        pen = QPen(P()["panel_border"])
        pen.setWidthF(0.8)
        p.setPen(pen)
        p.drawPath(path)


# ============================ 壁纸库 ============================


class CardDelegate(QStyledItemDelegate):
    CARD_W = 216
    CARD_H = 236
    THUMB_H = 112

    def __init__(self, page: "LibraryPage"):
        super().__init__(page)
        self.page = page

    def sizeHint(self, option, index) -> QSize:
        return QSize(self.CARD_W, self.CARD_H)

    @staticmethod
    def delete_rect(card_rect: QRect) -> QRect:
        return QRect(card_rect.right() - 56, card_rect.bottom() - 34, 48, 26)

    def paint(self, painter: QPainter, option, index) -> None:
        item = self.page.win.item_by_id(index.data(Qt.UserRole))
        if not item:
            return
        p = painter
        p.save()
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        if getattr(self.page, "dragging_id", None) == item.id:
            p.setOpacity(0.24)
        card = QRectF(option.rect).adjusted(2, 1, -2, -4)
        radius = 20.0
        path = QPainterPath()
        path.addRoundedRect(card, radius, radius)
        pal = P()
        dark = THEME["mode"] == "dark"
        hover = bool(option.state & QStyle.State_MouseOver)
        selected = bool(option.state & QStyle.State_Selected)

        # 液态玻璃卡片：轻量折射（中心+边缘两级透镜）+ 悬停抬升
        paint_liquid_glass(p, option.widget, card, radius, pal, dark, hover=hover, lite=True)

        # thumbnail：只圆顶部两角，与卡片贴合更利落
        thumb = QRectF(card.left(), card.top(), card.width(), self.THUMB_H)
        thumb_path = QPainterPath()
        thumb_path.moveTo(thumb.left(), thumb.bottom())
        thumb_path.lineTo(thumb.left(), thumb.top() + radius)
        thumb_path.quadTo(thumb.left(), thumb.top(), thumb.left() + radius, thumb.top())
        thumb_path.lineTo(thumb.right() - radius, thumb.top())
        thumb_path.quadTo(thumb.right(), thumb.top(), thumb.right(), thumb.top() + radius)
        thumb_path.lineTo(thumb.right(), thumb.bottom())
        thumb_path.closeSubpath()
        p.save()
        p.setClipPath(thumb_path)
        pix = load_thumb(item, 432, 230)
        if not pix.isNull():
            p.drawPixmap(thumb.toRect(), pix)
        else:
            cat_col = accent_of(self.page.win.bucket_of(item))
            grad = QLinearGradient(thumb.topLeft(), thumb.bottomRight())
            grad.setColorAt(0, cat_col.darker(160))
            grad.setColorAt(1, QColor("#23262D") if dark else QColor("#D8DCE3"))
            p.fillRect(thumb, grad)
            p.setPen(QColor(255, 255, 255, 42))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(thumb.right() - 46, thumb.top() + 48), 26, 26)
        # 只保留底部轻压暗，保证标签可读；去掉镜面反光
        shade = QLinearGradient(thumb.topLeft(), thumb.bottomLeft())
        shade.setColorAt(0.0, QColor(0, 0, 0, 0))
        shade.setColorAt(0.60, QColor(0, 0, 0, 12))
        shade.setColorAt(1.0, QColor(0, 0, 0, 112))
        p.fillRect(thumb, shade)
        p.restore()
        p.setPen(QPen(QColor(255, 255, 255, 24) if dark else QColor(255, 255, 255, 120), 0.8))
        p.setBrush(Qt.NoBrush)
        p.drawPath(thumb_path)
        # 封面与内容区交界：一条极细的玻璃亮线，让封面像嵌在玻璃里
        p.setPen(QPen(QColor(255, 255, 255, 16 if dark else 72), 0.8))
        p.drawLine(QPointF(card.left() + 10, thumb.bottom() + 0.6), QPointF(card.right() - 10, thumb.bottom() + 0.6))

        # 卡片描边（选中 / 悬停 / 常态）
        if selected:
            pen = QPen(QColor(pal["accent"]))
            pen.setWidthF(1.6)
        elif hover:
            pen = QPen(QColor(pal["panel_border_hover"]))
            pen.setWidthF(1.1)
        else:
            pen = QPen(QColor(pal["panel_border"]))
            pen.setWidthF(1.0)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

        # type badge（中性毛玻璃小胶囊）
        badge_text = type_label(item.type)
        bf = font(10, weight=600)
        fm = QFontMetrics(bf)
        bw = fm.horizontalAdvance(badge_text) + 18
        badge_rect = QRectF(card.left() + 10, card.top() + 10, bw, 22)
        badge_path = QPainterPath()
        badge_path.addRoundedRect(badge_rect, 11, 11)
        p.fillPath(badge_path, QColor(16, 17, 21, 158))
        p.setPen(QPen(QColor(255, 255, 255, 56), 0.8))
        p.setBrush(Qt.NoBrush)
        p.drawPath(badge_path)
        # 徽章顶部内高光：小胶囊也有玻璃厚度
        p.setPen(QPen(QColor(255, 255, 255, 42), 0.7))
        p.drawLine(QPointF(badge_rect.left() + 8, badge_rect.top() + 1.0), QPointF(badge_rect.right() - 8, badge_rect.top() + 1.0))
        p.setPen(QColor(250, 250, 252, 245))
        p.setFont(bf)
        p.drawText(badge_rect, Qt.AlignCenter, badge_text)

        # source tag on thumb
        tag = "本地" if item.upload else ("工坊" if item.source in ("workshop", "workshop_online") else "")
        if item.online:
            tag = "工坊 · 未订阅"
        if tag:
            tag_rect = QRectF(thumb.left(), thumb.bottom() - 23, thumb.width() - 10, 18)
            p.setFont(font(10, weight=600))
            p.setPen(QColor(0, 0, 0, 110))
            p.drawText(tag_rect.translated(0.6, 0.8), Qt.AlignRight | Qt.AlignVCenter, tag)
            p.setPen(QColor(255, 255, 255, 232))
            p.drawText(tag_rect, Qt.AlignRight | Qt.AlignVCenter, tag)

        # title
        title_rect = QRectF(card.left() + 12, card.top() + self.THUMB_H + 9, card.width() - 24, 21)
        title_font = font(14, bold=True)
        p.setFont(title_font)
        p.setPen(QColor(pal["text"]))
        fm_title = QFontMetrics(title_font)
        title = fm_title.elidedText(item.title, Qt.ElideRight, int(title_rect.width()))
        p.drawText(title_rect, Qt.AlignLeft | Qt.AlignVCenter, title)

        # meta
        meta_rect = QRectF(card.left() + 12, card.top() + self.THUMB_H + 33, card.width() - 24, 18)
        meta_font = font(11, weight=600)
        p.setFont(meta_font)
        p.setPen(QColor(pal["muted"]))
        fm_meta = QFontMetrics(meta_font)
        meta = fm_meta.elidedText(meta_text(item), Qt.ElideRight, int(meta_rect.width()))
        p.drawText(meta_rect, Qt.AlignLeft | Qt.AlignVCenter, meta)

        # footer pill
        bucket = self.page.win.bucket_of(item)
        is_manual = item.id in self.page.win.overrides
        if item.upload:
            label, fg, bg = "我上传的", pal["upload_fg"], pal["upload_bg"]
        elif item.online:
            label, fg, bg = "未订阅 · 去 Steam", pal["warn"], pal["manual_bg"]
        elif is_manual:
            label, fg, bg = "你选的", pal["manual_fg"], pal["manual_bg"]
        else:
            label, fg, bg = "自动归类", pal["auto_fg"], pal["auto_bg"]
        foot_f = font(10, weight=700)
        fm_foot = QFontMetrics(foot_f)
        fw = fm_foot.horizontalAdvance(label) + 20
        foot_rect = QRectF(card.left() + 12, card.bottom() - 31, fw, 22)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(bg))
        p.drawRoundedRect(foot_rect, 11, 11)
        # 同色系发丝描边，让状态胶囊更精致
        foot_border = QColor(fg)
        foot_border.setAlpha(46)
        p.setPen(QPen(foot_border, 0.8))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(foot_rect, 11, 11)
        p.setPen(QColor(fg))
        p.setFont(foot_f)
        p.drawText(foot_rect, Qt.AlignCenter, label)

        if item.upload:
            drect = QRectF(self.delete_rect(option.rect))
            drect.translate(0, -2)
            p.setFont(font(10, weight=600))
            p.setPen(QColor(pal["muted"]))
            p.drawText(drect, Qt.AlignCenter, "删除")
        p.restore()


class CardListWidget(QListWidget):
    cardDropped = Signal(str, str, int)
    deleteRequested = Signal(str)
    cardActivated = Signal(str)
    previewRequested = Signal(str)
    unassignRequested = Signal(str)
    applyRequested = Signal(str)

    def __init__(self, category_id: str, page: "LibraryPage"):
        super().__init__(page)
        self.category_id = category_id
        self.page = page
        self._drag_hover = False
        self._height = 80
        self.setViewMode(QListWidget.IconMode)
        self.setFlow(QListWidget.LeftToRight)
        self.setWrapping(True)
        self.setResizeMode(QListWidget.Adjust)
        self.setMovement(QListWidget.Static)
        self.setDragEnabled(False)
        self.setAcceptDrops(False)
        self.setDropIndicatorShown(False)
        self._insert_index = None
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.NoFocus)
        self.setUniformItemSizes(True)
        self.setGridSize(QSize(CardDelegate.CARD_W, CardDelegate.CARD_H))
        self.setSpacing(8)
        self.setMouseTracking(True)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.setStyleSheet("QListWidget { background: transparent; border: 0; outline: 0; }")
        self.setItemDelegate(CardDelegate(page))
        self.itemDoubleClicked.connect(lambda it: self.cardActivated.emit(it.data(Qt.UserRole)))
        self.customContextMenuRequested.connect(self._menu)
        self.setFixedHeight(84)

    def wheelEvent(self, event) -> None:
        event.ignore()

    def set_items(self, items: list[CardItem]) -> None:
        self.clear()
        for item in items:
            li = QListWidgetItem()
            li.setData(Qt.UserRole, item.id)
            li.setSizeHint(QSize(CardDelegate.CARD_W, CardDelegate.CARD_H))
            self.addItem(li)
        self.update_height()

    def update_height(self) -> None:
        n = self.count()
        if n == 0:
            h = 84
        else:
            width = max(self.width(), 400)
            cols = max(1, (width + 8) // (CardDelegate.CARD_W + 8))
            rows = (n + cols - 1) // cols
            h = rows * (CardDelegate.CARD_H + 8) + 4
        if h != self._height:
            self._height = h
            self.setFixedHeight(h)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.update_height()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self.count() == 0 or self._drag_hover:
            p = QPainter(self.viewport())
            p.setRenderHint(QPainter.Antialiasing, True)
            rect = QRectF(self.viewport().rect()).adjusted(2, 2, -2, -2)
            path = QPainterPath()
            path.addRoundedRect(rect, 18, 18)
            if self._drag_hover:
                p.fillPath(path, P()["drop_bg"])
                pen = QPen(QColor(P()["accent"]))
                pen.setWidthF(1.6)
                p.setPen(pen)
                p.drawPath(path)
            else:
                pen = QPen(P()["panel_border"])
                pen.setStyle(Qt.DashLine)
                pen.setWidthF(1.0)
                p.setPen(pen)
                p.drawPath(path)
                p.setPen(QColor(P()["muted"]))
                p.setFont(font(12, weight=600))
                p.drawText(rect, Qt.AlignCenter, "这个分类暂时是空的，把壁纸拖到这里就能归类")
            p.end()
        if self._drag_hover and self.count() > 0 and self._insert_index is not None:
            p = QPainter(self.viewport())
            p.setRenderHint(QPainter.Antialiasing, True)
            n = self.count()
            idx = max(0, min(int(self._insert_index), n))
            marker = QRectF()
            if idx < n:
                r = QRectF(self.visualItemRect(self.item(idx)))
                marker = QRectF(r.left() - 5.5, r.top() + 10, 3.6, r.height() - 20)
            else:
                r = QRectF(self.visualItemRect(self.item(n - 1)))
                vw = float(self.viewport().width())
                if r.right() + CardDelegate.CARD_W + 10 <= vw:
                    marker = QRectF(r.right() + 8.5, r.top() + 10, 3.6, r.height() - 20)
                else:
                    marker = QRectF(r.left() + 3, r.bottom() + 8.5, r.width() - 6, 3.6)
            acc = QColor(P()["accent"])
            glow = QColor(acc)
            glow.setAlpha(70)
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawRoundedRect(marker.adjusted(-2.5, -2.5, 2.5, 2.5), 4.2, 4.2)
            p.setBrush(acc)
            p.drawRoundedRect(marker, 1.8, 1.8)
            p.end()

    def insert_index_at(self, pos: QPoint) -> int:
        n = self.count()
        if n == 0:
            return 0
        for i in range(n):
            r = self.visualItemRect(self.item(i))
            if pos.y() < r.top() - 4:
                return i
            if pos.y() <= r.bottom() + 8 and pos.x() < r.center().x():
                return i
        return n

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            pos = event.position().toPoint()
            idx = self.indexAt(pos)
            if idx.isValid():
                item = self.page.win.item_by_id(idx.data(Qt.UserRole))
                if item and item.upload:
                    rect = CardDelegate.delete_rect(self.visualItemRect(idx))
                    if rect.contains(pos):
                        self.deleteRequested.emit(item.id)
                        return
                self.page.note_card_press(self, idx, event.globalPosition().toPoint(), pos)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.LeftButton and self.page.card_drag_update(event.globalPosition().toPoint()):
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self.page.card_drag_active():
            self.page.card_drag_finish(event.globalPosition().toPoint())
            event.accept()
            return
        self.page.card_drag_cancel_pending()
        super().mouseReleaseEvent(event)

    def startDrag(self, supportedActions) -> None:
        return
        item = self.currentItem()
        if not item:
            return
        drag = QDrag(self)
        mime = QMimeData()
        mime.setData(CARD_MIME, QByteArray(str(item.data(Qt.UserRole)).encode("utf-8")))
        drag.setMimeData(mime)
        rect = self.visualItemRect(item)
        if rect.isValid():
            pix = self.viewport().grab(rect)
            drag.setPixmap(pix)
            drag.setHotSpot(QPoint(rect.width() // 2, min(46, rect.height() // 2)))
        drag.exec(Qt.MoveAction)
        self._drag_hover = False
        self.viewport().update()

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasFormat(CARD_MIME):
            self._drag_hover = True
            self.viewport().update()
            event.setDropAction(Qt.MoveAction)
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasFormat(CARD_MIME):
            event.setDropAction(Qt.MoveAction)
            event.accept()
        else:
            event.ignore()

    def dragLeaveEvent(self, event) -> None:
        self._drag_hover = False
        self.viewport().update()
        super().dragLeaveEvent(event)

    def dropEvent(self, event) -> None:
        self._drag_hover = False
        self.viewport().update()
        if not event.mimeData().hasFormat(CARD_MIME):
            event.ignore()
            return
        card_id = bytes(event.mimeData().data(CARD_MIME)).decode("utf-8")
        pos = event.position().toPoint()
        idx = self.indexAt(pos)
        insert_at = idx.row() if idx.isValid() else self.count()
        event.setDropAction(Qt.MoveAction)
        event.accept()
        self.cardDropped.emit(card_id, self.category_id, insert_at)

    def _menu(self, pos: QPoint) -> None:
        idx = self.indexAt(pos)
        if not idx.isValid():
            return
        card_id = str(idx.data(Qt.UserRole))
        item = self.page.win.item_by_id(card_id)
        if not item:
            return
        menu = styled_menu(self)
        default_act = None
        if item.online:
            act = menu.addAction("去 Steam 订阅（Wallpaper Engine 工坊）")
            act.triggered.connect(lambda: self.page.win.open_workshop_item(item))
            default_act = act
            if item.file and Path(item.file).is_file():
                act = menu.addAction("预览")
                act.triggered.connect(lambda: self.previewRequested.emit(card_id))
        elif item.we_entry is not None:
            act = menu.addAction("设为桌面壁纸（Wallpaper Engine）")
            act.triggered.connect(lambda: self.applyRequested.emit(card_id))
            default_act = act
            if item.file and Path(item.file).is_file():
                act = menu.addAction("预览")
                act.triggered.connect(lambda: self.previewRequested.emit(card_id))
        elif item.upload and item.file and Path(item.file).is_file():
            act = menu.addAction("设为桌面壁纸")
            act.triggered.connect(lambda: self.applyRequested.emit(card_id))
            default_act = act
            act = menu.addAction("预览")
            act.triggered.connect(lambda: self.previewRequested.emit(card_id))
        if default_act is not None:
            menu.setDefaultAction(default_act)
            menu.addSeparator()
        sub = menu.addMenu("归到分组")
        for cat in CAT_LIST:
            act = sub.addAction(cat["title"])
            act.setCheckable(True)
            act.setChecked(self.page.win.bucket_of(item) == cat["id"])
            act.triggered.connect(lambda checked=False, cid=cat["id"]: self.cardDropped.emit(card_id, cid, 9999))
        if item.id in self.page.win.overrides:
            act = menu.addAction("改回自动归类")
            act.triggered.connect(lambda: self.unassignRequested.emit(card_id))
        if item.upload:
            menu.addSeparator()
            act = menu.addAction("删除这张壁纸")
            act.triggered.connect(lambda: self.deleteRequested.emit(card_id))
        menu.exec(self.viewport().mapToGlobal(pos))


class CategorySection(QWidget):
    def __init__(self, category: dict, items: list[CardItem], page: "LibraryPage"):
        super().__init__()
        self.category = category
        self.is_uncat = category["id"] == UNCATEGORIZED_ID
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14 if self.is_uncat else 0, 12 if self.is_uncat else 6, 14 if self.is_uncat else 0, 14 if self.is_uncat else 2)
        lay.setSpacing(8)

        head = QHBoxLayout()
        head.setSpacing(8)
        dot = QLabel()
        dot.setFixedSize(9, 9)
        dot.setStyleSheet(f"background: {category['accent']}; border-radius: 4px;")
        title = QLabel(category["title"])
        title.setProperty("role", "groupTitle")
        count = QLabel(f"{len(items)} 个")
        count.setProperty("role", "count")
        head.addWidget(dot)
        head.addWidget(title)
        head.addWidget(count)
        if self.is_uncat:
            need = QLabel("需要你选")
            need.setProperty("role", "count")
            head.addWidget(need)
        head.addStretch(1)
        lay.addLayout(head)

        desc = QLabel(category["desc"])
        desc.setProperty("role", "muted")
        desc.setStyleSheet("font-size: 12px; font-weight: 600;")
        lay.addWidget(desc)

        self.list = CardListWidget(category["id"], page)
        self.list.set_items(items)
        lay.addWidget(self.list)
        self.list.cardDropped.connect(page.win.handle_drop)
        self.list.deleteRequested.connect(page.win.delete_upload)
        self.list.cardActivated.connect(page.win.activate_card_default)
        self.list.previewRequested.connect(page.win.open_preview)
        self.list.unassignRequested.connect(page.win.unassign_card)
        self.list.applyRequested.connect(page.win.apply_wallpaper_item)

    def paintEvent(self, event) -> None:
        if not self.is_uncat:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, 22, 22)
        p.fillPath(path, P()["uncat_bg"])
        pen = QPen(P()["uncat_border"])
        pen.setStyle(Qt.DashLine)
        pen.setWidthF(1.1)
        p.setPen(pen)
        p.drawPath(path)


class DragGhost(QWidget):
    """跟着鼠标走的卡片浮层：带阴影、轻微缩放弹入，松手即归类。"""

    def __init__(self, win: "MainWindow", pix: QPixmap, hotspot: QPoint):
        super().__init__(win)
        self.win = win
        self.pix = pix
        self.hotspot = QPoint(hotspot)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.pad = 12
        self.resize(pix.width() + self.pad * 2, pix.height() + self.pad * 2 + 8)
        self._pos = QPointF(0.0, 0.0)
        self._target = QPointF(0.0, 0.0)
        self._scale = 0.86
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(150)
        self._anim.setStartValue(0.84)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._set_scale)

    def _set_scale(self, v) -> None:
        self._scale = float(v)
        self.update()

    def follow(self, global_pt: QPoint) -> None:
        local = self.win.mapFromGlobal(global_pt)
        self._target = QPointF(local.x() - self.hotspot.x() - self.pad, local.y() - self.hotspot.y() - self.pad)
        if not self.isVisible():
            self._pos = QPointF(self._target)
            self.move(round(self._pos.x()), round(self._pos.y()))
            self.show()
            self.raise_()
            self._anim.start()
            self._timer.start()
        self.update()

    def _tick(self) -> None:
        dx = self._target.x() - self._pos.x()
        dy = self._target.y() - self._pos.y()
        if abs(dx) < 0.2 and abs(dy) < 0.2:
            return
        self._pos = QPointF(self._pos.x() + dx * 0.46, self._pos.y() + dy * 0.46)
        self.move(round(self._pos.x()), round(self._pos.y()))

    def close_ghost(self) -> None:
        try:
            self._timer.stop()
            self._anim.stop()
        except Exception:
            pass
        self.hide()
        self.deleteLater()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        pad = float(self.pad)
        cw, ch = float(self.pix.width()), float(self.pix.height())
        cx, cy = pad + cw / 2.0, pad + ch / 2.0 + 3.0
        p.translate(cx, cy)
        p.scale(self._scale, self._scale)
        p.translate(-cx, -cy)
        base = QRectF(pad, pad - 2, cw, ch)
        # 柔和投影 + 提亮描边
        for i, (grow, alpha) in enumerate(((9, 20), (5, 34), (2, 48))):
            sp = QPainterPath()
            sp.addRoundedRect(base.adjusted(-grow * 0.4, -grow * 0.2 + 6, grow * 0.4, grow * 0.8 + 6), 24 + grow, 24 + grow)
            p.fillPath(sp, QColor(2, 8, 18, alpha))
        clip = QPainterPath()
        clip.addRoundedRect(base, 22, 22)
        p.save()
        p.setClipPath(clip)
        p.drawPixmap(int(base.left()), int(base.top()), self.pix)
        # 顶部高光
        hl = QLinearGradient(0, base.top(), 0, base.top() + 26)
        hl.setColorAt(0.0, QColor(255, 255, 255, 64))
        hl.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(QRectF(base.left(), base.top(), base.width(), 26), hl)
        p.restore()
        pen = QPen(QColor(P()["accent"]))
        pen.setWidthF(1.6)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(clip)
        p.end()


class LibraryPage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.win = win
        self.search_query = ""
        self.sections: dict[str, CategorySection] = {}
        self.dragging_id: str | None = None
        self._drag_pending = None
        self._drag_active = False
        self._drag_ghost: DragGhost | None = None
        self._drag_target: CardListWidget | None = None
        self._last_global = QPoint()
        self._drag_timer = QTimer(self)
        self._drag_timer.setInterval(16)
        self._drag_timer.timeout.connect(self._drag_tick)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 只有顶栏固定；标题、统计、规则说明与分组卡片一起滚动，从液态玻璃下经过
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.host = QWidget()
        self.host.setAttribute(Qt.WA_TranslucentBackground, True)
        self.vbox = QVBoxLayout(self.host)
        self.vbox.setContentsMargins(28, TOPBAR_H + 16, 28, 40)
        self.vbox.setSpacing(14)
        self.scroll.setWidget(self.host)
        style_transparent_scroll(self.scroll, self.host)
        root.addWidget(self.scroll, 1)

        self.top_wrap = QWidget()
        self.top_wrap.setAttribute(Qt.WA_TranslucentBackground, True)
        top = self.top_wrap
        top_lay = QVBoxLayout(top)
        top_lay.setContentsMargins(0, 0, 0, 10)
        top_lay.setSpacing(10)

        title_row = QHBoxLayout()
        title_row.setSpacing(16)
        left = QVBoxLayout()
        left.setSpacing(2)
        kicker = QLabel("WALLPAPER ENGINE · 431960 · LIBRARY")
        kicker.setProperty("role", "kicker")
        title = QLabel("你的壁纸库，自动分好类")
        title.setProperty("role", "title")
        sub = QLabel("双击卡片直接换壁纸 · 右键预览 / 归类 · 按住拖动整理")
        sub.setProperty("role", "muted")
        sub.setStyleSheet("font-size: 12.5px; font-weight: 600;")
        left.addWidget(kicker)
        left.addWidget(title)
        left.addWidget(sub)
        title_row.addLayout(left, 1)

        # 一键套用主入口：与标题同行靠右，跳过首次引导的用户进来一眼看到该点什么
        self.apply_btn = QPushButton("一键套用我的壁纸排期")
        self.apply_btn.setObjectName("libApplyBtn")
        self.apply_btn.setFixedHeight(40)
        self.apply_btn.setMinimumWidth(236)
        self.apply_btn.setCursor(Qt.PointingHandCursor)
        self.apply_btn.setToolTip("按你已安装的 Wallpaper Engine 壁纸排好未来一年的节日 / 季节换壁纸；今天没有匹配时保留你当前的壁纸")
        self.apply_btn.clicked.connect(self.win.apply_onboarding_preset)
        title_row.addWidget(self.apply_btn, 0, Qt.AlignVCenter | Qt.AlignRight)
        top_lay.addLayout(title_row)

        btns = QHBoxLayout()
        btns.setSpacing(8)
        btns.setAlignment(Qt.AlignVCenter)
        self.upload_btn = QPushButton("  上传壁纸")
        self.upload_btn.setObjectName("primaryBtn")
        self.upload_btn.setFixedHeight(35)
        self.upload_btn.setIcon(make_glyph("upload", 17, P()["accent_text"]))
        self.upload_btn.setIconSize(QSize(16, 16))
        self.upload_btn.setCursor(Qt.PointingHandCursor)
        self.upload_btn.setToolTip("上传本地图片或视频作为壁纸")
        self.upload_btn.clicked.connect(self.choose_files)
        self.rescan_btn = QPushButton("重新扫描")
        self.rescan_btn.setObjectName("ghostBtn")
        self.rescan_btn.setFixedHeight(35)
        self.rescan_btn.setCursor(Qt.PointingHandCursor)
        self.rescan_btn.clicked.connect(self.rescan)
        self.online_btn = QPushButton("刷新工坊冬日")
        self.online_btn.setObjectName("ghostBtn")
        self.online_btn.setFixedHeight(35)
        self.online_btn.setCursor(Qt.PointingHandCursor)
        self.online_btn.setToolTip("联网从 Steam 创意工坊搜索 winter 相关真实壁纸，更新冬日推荐")
        self.online_btn.clicked.connect(lambda: self.win.refresh_winter_online(force=True, notify=True))
        self.random_btn = QPushButton("  随机壁纸")
        self.random_btn.setObjectName("ghostBtn")
        self.random_btn.setFixedHeight(35)
        self.random_btn.setIcon(make_glyph("shuffle", 16, P()["icon"]))
        self.random_btn.setIconSize(QSize(15, 15))
        self.random_btn.setCursor(Qt.PointingHandCursor)
        self.random_btn.setToolTip("不限节日分类，从壁纸库里随机挑一张已安装的壁纸直接换上桌面")
        self.random_btn.clicked.connect(self.win.apply_random_wallpaper)
        btns.addWidget(self.upload_btn)
        btns.addWidget(self.online_btn)
        btns.addWidget(self.rescan_btn)
        btns.addWidget(self.random_btn)
        btns.addStretch(1)
        top_lay.addLayout(btns)

        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)
        self.stat_total = StatCard("壁纸总数")
        self.stat_own = StatCard("我上传的")
        self.stat_auto = StatCard("自动归类")
        self.stat_pending = StatCard("待你决定（未归类）")
        for card in (self.stat_total, self.stat_own, self.stat_auto, self.stat_pending):
            stats_row.addWidget(card, 1)
        top_lay.addLayout(stats_row)

        strip = GlassFrame(18)
        strip_lay = QHBoxLayout(strip)
        strip_lay.setContentsMargins(16, 9, 16, 9)
        self.rule_note = QLabel(
            "<b>识别规则（标题为主，创意工坊标签为辅）：</b> 夏日 / 夏天 / 盛夏 / summer / 海边 / 泳池 → 夏日系列；"
            "圣诞 / 平安夜 / xmas / 圣诞树 → 圣诞系列；立冬 / 冬至 / 节气 → 节气系列。"
            "不用「夏 / 冬 / 雪」这种单字关键词，避免把「夏目友人帐」误判成夏日。　"
            "左键按住卡片可跨分组拖动、同组排序；双击卡片直接设为壁纸；右键可设为壁纸、预览或归类。\n"
            "已安装的工坊壁纸会同步显示场景 / 视频 / 网页类型；「未订阅」的工坊推荐双击会打开 Steam 订阅页。"
        )
        self.rule_note.setTextFormat(Qt.RichText)
        self.rule_note.setWordWrap(True)
        self.rule_note.setProperty("role", "muted")
        self.rule_note.setStyleSheet("font-size: 11.5px; font-weight: 600;")
        strip_lay.addWidget(self.rule_note)
        top_lay.addWidget(strip)
        self.vbox.addWidget(self.top_wrap)
        self.vbox.addStretch(1)
        try:
            self.scroll.verticalScrollBar().valueChanged.connect(self.win.notify_glass)
        except Exception:
            pass
        self.refresh_apply_bar()

    def refresh_apply_bar(self) -> None:
        """按是否已套用预设更新主按钮文案，跳过引导的用户始终有明确入口。"""
        applied = bool(getattr(self.win, "onboarded", False)) and bool(getattr(self.win, "preset_meta", None))
        if applied:
            self.apply_btn.setText("重新套用推荐壁纸排期")
        else:
            self.apply_btn.setText("一键套用我的壁纸排期")

    def _card_matches(self, item: CardItem, tokens: list[str]) -> bool:
        bucket = CAT_BY_ID.get(self.win.bucket_of(item), {})
        hay = " ".join(
            [
                item.title,
                " ".join(item.tags),
                type_label(item.type),
                meta_text(item),
                str(bucket.get("title", "")),
                "视频" if item.type == "video" else "",
                "图片" if item.type == "image" else "",
                "场景" if item.type == "scene" else "",
                "网页" if item.type == "web" else "",
                "工坊" if (item.source == "workshop" or item.online) else "",
                "上传" if item.upload else "",
                "未订阅" if item.online else "",
            ]
        ).lower()
        return all(tok in hay for tok in tokens)

    def rebuild(self, flash_id: str | None = None) -> None:
        scroll_val = self.scroll.verticalScrollBar().value()
        self.refresh_apply_bar()
        while self.vbox.count():
            child = self.vbox.takeAt(0)
            w = child.widget()
            if w is not None and w is not self.top_wrap:
                w.deleteLater()
        self.sections = {}
        items_all = self.win.cards
        self.vbox.addWidget(self.top_wrap)
        query = (self.search_query or "").strip()
        tokens = [t for t in query.lower().split() if t]
        pending = len(self.win.items_in(UNCATEGORIZED_ID))
        own = sum(1 for it in items_all if it.upload)
        self.stat_total.set_value(len(items_all))
        self.stat_own.set_value(own)
        self.stat_auto.set_value(len(items_all) - pending)
        self.stat_pending.set_value(pending)

        shown = 0
        built: list[CategorySection] = []
        for cat in CAT_LIST:
            items = self.win.items_in(cat["id"])
            if tokens:
                items = [it for it in items if self._card_matches(it, tokens)]
                if not items:
                    continue
            sec = CategorySection(cat, items, self)
            self.sections[cat["id"]] = sec
            built.append(sec)
            shown += len(items)

        if tokens:
            bar = GlassFrame(22)
            bl = QHBoxLayout(bar)
            bl.setContentsMargins(18, 8, 14, 8)
            bl.setSpacing(10)
            lab = QLabel(f"搜索「{query}」 · 找到 {shown} 张壁纸")
            lab.setStyleSheet("font-size: 12.5px; font-weight: 600;")
            bl.addWidget(lab, 1)
            if shown == 0:
                tip = QLabel("试试搜「圣诞」「雪」「视频」「场景」或分组名")
                tip.setProperty("role", "muted")
                tip.setStyleSheet("font-size: 11.5px; font-weight: 600;")
                bl.addWidget(tip, 0)
            clear_btn = QPushButton("清除搜索")
            clear_btn.setObjectName("searchClearBtn")
            clear_btn.setFixedHeight(28)
            clear_btn.setCursor(Qt.PointingHandCursor)
            clear_btn.clicked.connect(self._clear_search)
            bl.addWidget(clear_btn, 0)
            self.vbox.addWidget(bar)

        for sec in built:
            self.vbox.addWidget(sec)

        if tokens and shown == 0:
            empty = GlassFrame(22)
            el = QVBoxLayout(empty)
            el.setContentsMargins(24, 22, 24, 22)
            el.setSpacing(8)
            el.setAlignment(Qt.AlignCenter)
            t1 = QLabel("没有找到匹配的壁纸")
            t1.setProperty("role", "groupTitle")
            t1.setAlignment(Qt.AlignCenter)
            t2 = QLabel("换个关键词试试，或清除搜索查看全部壁纸。")
            t2.setProperty("role", "muted")
            t2.setAlignment(Qt.AlignCenter)
            t2.setStyleSheet("font-size: 12px; font-weight: 600;")
            b1 = QPushButton("清除搜索")
            b1.setObjectName("primaryBtn")
            b1.setFixedHeight(32)
            b1.setCursor(Qt.PointingHandCursor)
            b1.clicked.connect(self._clear_search)
            el.addWidget(t1)
            el.addWidget(t2)
            el.addSpacing(4)
            el.addWidget(b1, 0, Qt.AlignCenter)
            self.vbox.addWidget(empty)

        self.vbox.addStretch(1)
        QTimer.singleShot(0, lambda: self.scroll.verticalScrollBar().setValue(0 if tokens else scroll_val))
        if flash_id:
            QTimer.singleShot(60, lambda: self._reveal(flash_id))

    def _clear_search(self) -> None:
        sb = getattr(self.win.topbar, "search_box", None)
        if sb is not None:
            sb.clear_search()
        else:
            self.search_query = ""
            self.rebuild()

    def _reveal(self, card_id: str) -> None:
        cat = self.win.bucket_of_id(card_id)
        sec = self.sections.get(cat)
        if not sec:
            return
        for i in range(sec.list.count()):
            if sec.list.item(i).data(Qt.UserRole) == card_id:
                sec.list.setCurrentRow(i)
                self.scroll.ensureWidgetVisible(sec, 0, 120)
                break

    # ---------- 卡片自定义拖拽：跟手浮层 + 跨分组归类 + 同组排序 ----------
    def note_card_press(self, lst: CardListWidget, idx, global_pt: QPoint, local_pt: QPoint) -> None:
        it = lst.item(idx.row())
        if not it:
            return
        rect = lst.visualItemRect(it)
        self._drag_pending = {
            "card_id": str(it.data(Qt.UserRole)),
            "list": lst,
            "start": QPoint(global_pt),
            "hotspot": QPoint(local_pt.x() - rect.left(), local_pt.y() - rect.top()),
            "rect": QRect(rect),
        }
        self._drag_active = False
        self._last_global = QPoint(global_pt)

    def card_drag_active(self) -> bool:
        return self._drag_active

    def card_drag_cancel_pending(self) -> None:
        if not self._drag_active:
            self._drag_pending = None

    def card_drag_update(self, global_pt: QPoint) -> bool:
        if self._drag_active:
            self._last_global = QPoint(global_pt)
            if self._drag_ghost is not None:
                self._drag_ghost.follow(global_pt)
            self._set_drag_target(self._target_at(global_pt))
            return True
        pend = self._drag_pending
        if not pend:
            return False
        d = global_pt - pend["start"]
        if abs(d.x()) + abs(d.y()) < 7:
            return False
        # 开始拖拽
        lst: CardListWidget = pend["list"]
        rect: QRect = pend["rect"]
        pix = lst.viewport().grab(rect)
        hot = QPoint(pend["hotspot"])
        hot.setX(max(6, min(hot.x(), max(6, rect.width() - 6))))
        hot.setY(max(6, min(hot.y(), max(6, rect.height() - 6))))
        self._drag_active = True
        self.dragging_id = pend["card_id"]
        self._drag_ghost = DragGhost(self.win, pix, hot)
        self._drag_ghost.follow(global_pt)
        QApplication.setOverrideCursor(Qt.ClosedHandCursor)
        self._drag_timer.start()
        lst.viewport().update()
        self._set_drag_target(self._target_at(global_pt))
        return True

    def _target_at(self, global_pt: QPoint) -> CardListWidget | None:
        w = QApplication.widgetAt(global_pt)
        while w is not None and w is not self.win:
            if isinstance(w, CardListWidget):
                return w
            parent = w.parentWidget()
            if isinstance(parent, CategorySection):
                return parent.list
            w = parent
        return None

    def _set_drag_target(self, lst: CardListWidget | None) -> None:
        old = self._drag_target
        if old is not None and old is not lst:
            old._drag_hover = False
            old._insert_index = None
            old.viewport().update()
        self._drag_target = lst
        if lst is None:
            return
        local = lst.viewport().mapFromGlobal(self._last_global)
        idx = lst.insert_index_at(local)
        lst._drag_hover = True
        lst._insert_index = idx
        lst.viewport().update()

    def _drag_tick(self) -> None:
        if not self._drag_active:
            self._drag_timer.stop()
            return
        # 拖到顶栏下方 / 窗口底部时自动滚动
        local = self.win.mapFromGlobal(self._last_global)
        sb = self.scroll.verticalScrollBar()
        step = 0
        if local.y() < TOPBAR_H + 86:
            step = -16 if local.y() > TOPBAR_H else -26
        elif local.y() > self.win.height() - 74:
            step = 18
        if step:
            before = sb.value()
            sb.setValue(before + step)
            if sb.value() != before:
                self._set_drag_target(self._target_at(self._last_global))
                QTimer.singleShot(0, self.win.notify_glass)

    def card_drag_finish(self, global_pt: QPoint) -> None:
        if not self._drag_active:
            self._drag_pending = None
            return
        self._last_global = QPoint(global_pt)
        self._set_drag_target(self._target_at(global_pt))
        lst = self._drag_target
        card_id = self.dragging_id or ""
        insert_at = 9999
        if lst is not None:
            local = lst.viewport().mapFromGlobal(global_pt)
            insert_at = lst.insert_index_at(local)
            lst._drag_hover = False
            lst._insert_index = None
            lst.viewport().update()
        self._drag_timer.stop()
        if self._drag_ghost is not None:
            self._drag_ghost.close_ghost()
            self._drag_ghost = None
        try:
            QApplication.restoreOverrideCursor()
        except Exception:
            pass
        self._drag_active = False
        self._drag_pending = None
        self._drag_target = None
        self.dragging_id = None
        for sec in self.sections.values():
            sec.list.viewport().update()
        if lst is not None and card_id:
            self.win.handle_drop(card_id, lst.category_id, insert_at)

    def scroll_value(self) -> int:
        return self.scroll.verticalScrollBar().value()

    def set_scroll_value(self, value: int) -> None:
        self.scroll.verticalScrollBar().setValue(value)

    def choose_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self.win,
            "选择图片或视频作为壁纸",
            str(Path.home()),
            "图片或视频 (*.png *.jpg *.jpeg *.webp *.gif *.bmp *.avif *.mp4 *.webm *.mov *.m4v *.ogv *.avi);;所有文件 (*.*)",
        )
        if paths:
            self.win.upload_paths([Path(p) for p in paths])

    def rescan(self) -> None:
        self.win.rescan_all()


# ============================ 日历排期 / 年度日历 ============================


SCHED_THUMBS: dict[str, QPixmap] = {}


def sched_thumb_pix(win: "MainWindow", plan: DayPlan, pack: Pack | None) -> QPixmap:
    # 只展示当天真正匹配到的已安装 Wallpaper Engine 壁纸预览；没有匹配就画渐变，不拿内置占位图充数
    match = win.pick_wallpaper_for_plan(plan)
    path = Path(match.file) if match and match.file and Path(match.file).is_file() else None
    if path is None:
        return QPixmap()
    key = str(path.resolve())
    pix = SCHED_THUMBS.get(key)
    if pix is None:
        # 按缩略图 2x 尺寸直接解码 JPEG，比整图解码快很多
        try:
            reader = QImageReader(str(path))
            reader.setAutoTransform(True)
            reader.setScaledSize(QSize(188, 108))
            img = reader.read()
            pix = QPixmap.fromImage(img) if not img.isNull() else QPixmap(str(path))
        except Exception:
            pix = QPixmap(str(path))
        if len(SCHED_THUMBS) > 80:
            SCHED_THUMBS.clear()
        SCHED_THUMBS[key] = pix
    return pix


class ScheduleDelegate(QStyledItemDelegate):
    """日历排期行：直接绘制，不为 88 天创建几百个 QWidget，切换/改主题都不卡。"""

    ROW_H = 90

    def __init__(self, page: "SchedulePage"):
        super().__init__(page)
        self.page = page

    def sizeHint(self, option, index) -> QSize:
        return QSize(120, self.ROW_H)

    def _draw_thumb(self, p: QPainter, rect: QRectF, plan: DayPlan, pack: Pack | None) -> None:
        pix = sched_thumb_pix(self.page.win, plan, pack)
        rp = QPainterPath()
        rp.addRoundedRect(rect, 11, 11)
        p.save()
        p.setClipPath(rp)
        if not pix.isNull():
            scaled = pix.scaled(rect.size().toSize(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            x = int(rect.left() + (rect.width() - scaled.width()) / 2)
            y = int(rect.top() + (rect.height() - scaled.height()) / 2)
            p.drawPixmap(x, y, scaled)
        else:
            grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            grad.setColorAt(0.0, QColor("#3A3D45") if THEME["mode"] == "dark" else QColor("#C9CED6"))
            grad.setColorAt(1.0, QColor("#23252B") if THEME["mode"] == "dark" else QColor("#E2E5EA"))
            p.fillRect(rect, grad)
        p.restore()
        pen = QPen(P()["panel_border"])
        pen.setWidthF(0.8)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(rect, 11, 11)

    def paint(self, painter: QPainter, option, index) -> None:
        plan = index.data(Qt.UserRole)
        if not isinstance(plan, DayPlan):
            return
        p = painter
        p.save()
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        rect = QRectF(option.rect).adjusted(2, 1, -2, -9.5)
        pal = P()
        dark = THEME["mode"] == "dark"
        path = QPainterPath()
        path.addRoundedRect(rect, 18, 18)
        # 液态玻璃行卡：轻量折射 + 统一边缘材质
        paint_liquid_glass(p, option.widget, rect, 18, pal, dark, lite=True)
        hl = isinstance(getattr(self.page, "highlight_date", None), date) and plan.date == self.page.highlight_date
        if hl:
            pen = QPen(QColor(pal["accent"]))
            pen.setWidthF(1.6)
        else:
            pen = QPen(QColor(pal["panel_border"]))
            pen.setWidthF(1.0)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

        pack = self.page.win.packs.get(plan.pack)
        color = QColor(pack.color if pack else "#6E8BB0")
        d = plan.date
        date_col = color.lighter(138) if dark else color.darker(118)
        p.setPen(date_col)
        p.setFont(font(20, bold=True))
        p.drawText(QRectF(rect.left() + 14, rect.top() + 12, 70, 27), Qt.AlignLeft | Qt.AlignVCenter, f"{d.month}/{d.day}")
        p.setPen(QColor(pal["muted"]))
        p.setFont(font(10, weight=600))
        wd = f"周{plan.weekday_cn.replace('周', '')}"
        p.drawText(QRectF(rect.left() + 14, rect.top() + 40, 68, 17), Qt.AlignLeft | Qt.AlignVCenter, wd)

        thumb_w, thumb_h = 94.0, 54.0
        thumb_rect = QRectF(rect.right() - 14 - thumb_w, rect.top() + (rect.height() - thumb_h) / 2, thumb_w, thumb_h)

        trig_text = "特殊日" if plan.is_special else "年度轮换"
        f_trig = font(10, weight=700)
        fm_t = QFontMetrics(f_trig)
        trig_w = fm_t.horizontalAdvance(trig_text) + 20
        trig_rect = QRectF(thumb_rect.left() - 12 - trig_w, rect.top() + (rect.height() - 22) / 2, trig_w, 22)
        if plan.is_special:
            t_fg = "#FFD98A" if dark else "#8A5300"
            t_bg = QColor(255, 159, 10, 30) if dark else QColor(255, 159, 10, 34)
        else:
            t_fg = "#9CCBFF" if dark else "#0A6FD6"
            t_bg = QColor(10, 132, 255, 28) if dark else QColor(0, 122, 255, 26)
        p.setPen(Qt.NoPen)
        p.setBrush(t_bg)
        p.drawRoundedRect(trig_rect, 11, 11)
        p.setPen(QColor(t_fg))
        p.setFont(f_trig)
        p.drawText(trig_rect, Qt.AlignCenter, trig_text)

        self._draw_thumb(p, thumb_rect, plan, pack)

        mid_l = rect.left() + 62 + 14
        mid_r = trig_rect.left() - 12
        mid_w = max(24.0, mid_r - mid_l)
        title = plan.label or plan.rule_name or plan.trigger
        f_title = font(13, weight=700)
        p.setPen(QColor(pal["text"]))
        p.setFont(f_title)
        fm1 = QFontMetrics(f_title)
        p.drawText(
            QRectF(mid_l, rect.top() + 9, mid_w, 20),
            Qt.AlignLeft | Qt.AlignVCenter,
            fm1.elidedText(title, Qt.ElideRight, int(mid_w)),
        )
        sub_bits = [plan.lunar_text or "", plan.term or ""]
        match = self.page.win.pick_wallpaper_for_plan(plan)
        if match:
            sub_bits.append(f"WE 壁纸：{match.title}")
        else:
            sub_bits.append(f"主题：{pack.title if pack else plan.pack} · 未安装匹配壁纸")
        sub = " · ".join([b for b in sub_bits if b])
        f_sub = font(11, weight=600)
        p.setPen(QColor(pal["muted"]))
        p.setFont(f_sub)
        fm2 = QFontMetrics(f_sub)
        p.drawText(
            QRectF(mid_l, rect.top() + 29, mid_w, 17),
            Qt.AlignLeft | Qt.AlignVCenter,
            fm2.elidedText(sub, Qt.ElideRight, int(mid_w)),
        )
        msg = plan.message or ""
        if msg:
            f_msg = font(10, weight=600)
            p.setPen(QColor(pal["muted"]))
            p.setFont(f_msg)
            fm3 = QFontMetrics(f_msg)
            p.drawText(
                QRectF(mid_l, rect.top() + 46, mid_w, 16),
                Qt.AlignLeft | Qt.AlignVCenter,
                fm3.elidedText(msg, Qt.ElideRight, int(mid_w)),
            )
        p.restore()


class SchedulePage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 只有顶栏固定：标题、统计卡与排期列表一起放进滚动区
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.host = QWidget()
        self.host.setAttribute(Qt.WA_TranslucentBackground, True)
        vbox = QVBoxLayout(self.host)
        vbox.setContentsMargins(28, TOPBAR_H + 16, 28, 30)
        vbox.setSpacing(10)
        self.scroll.setWidget(self.host)
        style_transparent_scroll(self.scroll, self.host)
        root.addWidget(self.scroll, 1)

        header = QHBoxLayout()
        left = QVBoxLayout()
        left.setSpacing(2)
        k = QLabel("SCHEDULE · 2027")
        k.setProperty("role", "kicker")
        t = QLabel("日历排期：到什么日子，换什么壁纸")
        t.setProperty("role", "pageTitle")
        sub = QLabel("按公历节日、农历、二十四节气、生日与纪念日自动生成；特殊日会临时插队，第二天回到年度轮换节奏。")
        sub.setProperty("role", "muted")
        sub.setStyleSheet("font-size: 12.5px; font-weight: 600;")
        sub.setWordWrap(True)
        self.sub = sub
        left.addWidget(k)
        left.addWidget(t)
        left.addWidget(sub)
        header.addLayout(left, 1)
        vbox.addLayout(header)

        stats_wrap = QWidget()
        stats_wrap.setAttribute(Qt.WA_TranslucentBackground, True)
        stats_row = QHBoxLayout(stats_wrap)
        stats_row.setContentsMargins(0, 0, 0, 0)
        stats_row.setSpacing(12)
        self.stat_special = StatCard("2027 年特殊日")
        self.stat_changes = StatCard("全年轮换")
        self.stat_today = StatCard("今日安排")
        for card in (self.stat_special, self.stat_changes, self.stat_today):
            stats_row.addWidget(card, 1)
        vbox.addWidget(stats_wrap)

        self.list = QListWidget()
        self.list.setFrameShape(QFrame.NoFrame)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.setSelectionMode(QAbstractItemView.NoSelection)
        self.list.setFocusPolicy(Qt.NoFocus)
        self.list.setUniformItemSizes(True)
        self.list.setMouseTracking(False)
        self.list.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.list.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.list.setStyleSheet(
            "QListWidget { background: transparent; border: 0; }"
            "QListWidget::item { background: transparent; border: 0; }"
        )
        self.list.setItemDelegate(ScheduleDelegate(self))
        self.list.setFixedHeight(ScheduleDelegate.ROW_H)
        vbox.addWidget(self.list)
        vbox.addStretch(1)
        try:
            self.scroll.verticalScrollBar().valueChanged.connect(self.win.notify_glass)
        except Exception:
            pass
        self._built = False
        self.highlight_date: date | None = None

    def goto_date(self, d: date) -> None:
        row = -1
        matched: date | None = None
        nearest = -1
        nearest_date: date | None = None
        for i in range(self.list.count()):
            it = self.list.item(i)
            pl = it.data(Qt.UserRole)
            if not isinstance(pl, DayPlan):
                continue
            if pl.date == d:
                row = i
                matched = pl.date
                break
            if pl.date >= d and nearest < 0:
                nearest = i
                nearest_date = pl.date
        if row < 0 and nearest >= 0:
            row = nearest
            matched = nearest_date
        self.highlight_date = matched
        if row >= 0:
            target = max(0, row * ScheduleDelegate.ROW_H - 76)
            sb = self.scroll.verticalScrollBar()
            sb.setValue(target)
            QTimer.singleShot(0, lambda: sb.setValue(target))
        self.list.viewport().update()

    def refresh_theme(self) -> None:
        self.list.viewport().update()
        for card in (self.stat_special, self.stat_changes, self.stat_today):
            card.update()
        self.host.update()
        self.scroll.viewport().update()
        self.update()

    def rebuild(self) -> None:
        self.list.clear()
        today = date.today()
        year = today.year + (1 if today.month == 12 else 0)
        preset_on = bool(getattr(self.win, "preset_meta", None))
        if preset_on:
            self.sub.setText("已按你已安装的壁纸套用推荐预设：只保留有对应壁纸的节日与季节，缺失类目和二十四节气自动跳过；「年度轮换」用现有壁纸补位。")
        else:
            self.sub.setText("按公历节日、农历、二十四节气、生日与纪念日自动生成；特殊日会临时插队，第二天回到年度轮换节奏。")
        try:
            self.stat_special.label.setText(f"{year} 年特殊日")
            plans = self.win.year_plans(year)
            changes = [p for p, _prev in iter_changes(plans)]
            for pl in changes:
                pack = self.win.packs.get(pl.pack)
                sched_thumb_pix(self.win, pl, pack)
        except Exception as exc:
            it = QListWidgetItem(f"生成排期失败：{exc}")
            it.setSizeHint(QSize(100, 44))
            self.list.addItem(it)
            self.list.setFixedHeight(44)
            return
        specials = sum(1 for p in changes if p.is_special)
        self.stat_special.set_value(f"{specials} 天")
        self.stat_changes.set_value(f"{len(changes)} 次")
        self.stat_today.set_value(self.win.today_plan_text())
        self.list.setUpdatesEnabled(False)
        for plan in changes:
            it = QListWidgetItem()
            it.setData(Qt.UserRole, plan)
            it.setSizeHint(QSize(100, ScheduleDelegate.ROW_H))
            self.list.addItem(it)
        self.list.setUpdatesEnabled(True)
        self.list.setFixedHeight(max(ScheduleDelegate.ROW_H, len(changes) * ScheduleDelegate.ROW_H + 4))
        self.scroll.verticalScrollBar().setValue(0)

    def refresh_theme(self) -> None:
        """配色在绘制时读取主题，只需重绘可见行。"""
        self.list.viewport().update()
        for card in (self.stat_special, self.stat_changes, self.stat_today):
            card.update()
        self.host.update()
        self.scroll.viewport().update()
        self.update()


class MonthCard(QWidget):
    def __init__(self, year: int, month: int, day_map: dict[date, DayPlan], packs: dict[str, Pack]):
        super().__init__()
        self.year = year
        self.month = month
        self.day_map = day_map
        self.packs = packs
        self.selected_date: date | None = None
        self.hover_date: date | None = None
        self.on_day_clicked = None
        self._cells: list[tuple[date, QRectF]] = []
        self.setFixedHeight(198)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)

    def _cell_at(self, pos: QPointF) -> date | None:
        for d, r in self._cells:
            if r.adjusted(-1, -1, 1, 1).contains(pos):
                return d
        return None

    def mouseMoveEvent(self, event) -> None:
        d = self._cell_at(event.position())
        if d != self.hover_date:
            self.hover_date = d
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:
        if self.hover_date is not None:
            self.hover_date = None
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            d = self._cell_at(event.position())
            if d is not None:
                self.selected_date = d
                self.update()
                if callable(self.on_day_clicked):
                    self.on_day_clicked(d)
                event.accept()
                return
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        pal = P()
        dark = THEME["mode"] == "dark"
        outer = QRectF(self.rect())
        rect = outer.adjusted(2, 1.5, -2, -4.0)
        path = QPainterPath()
        path.addRoundedRect(rect, 20, 20)
        # 液态玻璃月卡：轻量折射 + 统一边缘材质
        paint_liquid_glass(p, self, rect, 20, pal, dark, lite=True)

        left, top = rect.left() + 14, rect.top() + 11
        right = rect.right() - 14
        p.setPen(QColor(pal["text"]))
        p.setFont(font(15, bold=True))
        p.drawText(QRectF(left, top, 66, 22), Qt.AlignLeft | Qt.AlignVCenter, f"{self.month} 月")
        p.setPen(QColor(pal["faint"]))
        p.setFont(font(9, weight=700))
        abbr = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"][self.month - 1]
        p.drawText(QRectF(left + 66, top, 64, 22), Qt.AlignLeft | Qt.AlignVCenter, abbr)

        weeks = ["一", "二", "三", "四", "五", "六", "日"]
        cols = 7
        grid_left = left
        grid_w = right - left
        cell_w = grid_w / cols
        head_y = top + 28
        p.setFont(font(9, weight=600))
        for i, w in enumerate(weeks):
            p.setPen(QColor(pal["faint"]))
            p.drawText(QRectF(grid_left + i * cell_w, head_y, cell_w, 15), Qt.AlignCenter, w)

        first = date(self.year, self.month, 1)
        start_col = first.weekday()
        days_in_month = (date(self.year + (self.month == 12), 1 if self.month == 12 else self.month + 1, 1) - first).days
        body_top = head_y + 18
        body_h = rect.bottom() - 12 - body_top
        row_h = body_h / 6.0
        today = date.today()
        self._cells = []
        accent = QColor(pal["accent"])
        for d in range(1, days_in_month + 1):
            cur = date(self.year, self.month, d)
            idx = start_col + d - 1
            r, c = divmod(idx, cols)
            cx = grid_left + c * cell_w
            cy = body_top + r * row_h
            cell = QRectF(cx + 1.5, cy + 1, cell_w - 3, row_h - 2)
            self._cells.append((cur, cell))
            plan = self.day_map.get(cur)
            special = bool(plan and plan.is_special)
            if cur == today:
                p.setPen(Qt.NoPen)
                p.setBrush(pal["today"])
                p.drawRoundedRect(cell, 6, 6)
            if special and plan is not None:
                pk = self.packs.get(plan.pack)
                col = QColor(pk.color if pk else pal["accent"])
                if THEME["mode"] == "light":
                    col = col.darker(105)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(col.red(), col.green(), col.blue(), 72 if THEME["mode"] == "dark" else 52))
                p.drawRoundedRect(cell, 6, 6)
                p.setBrush(col)
                p.drawEllipse(QPointF(cell.center().x(), cell.bottom() - 4.5), 2.1, 2.1)
            if cur == self.selected_date:
                p.setPen(Qt.NoPen)
                fill = QColor(accent)
                fill.setAlpha(78 if THEME["mode"] == "dark" else 58)
                p.setBrush(fill)
                p.drawRoundedRect(cell, 6, 6)
                ring = QPen(accent)
                ring.setWidthF(1.6)
                p.setPen(ring)
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(cell, 6, 6)
            elif cur == self.hover_date:
                p.setPen(Qt.NoPen)
                hv = QColor(255, 255, 255, 20) if THEME["mode"] == "dark" else QColor(10, 30, 60, 18)
                p.setBrush(hv)
                p.drawRoundedRect(cell, 6, 6)
            p.setPen(QColor(pal["text"] if special or cur == today or cur == self.selected_date else pal["muted"]))
            p.setFont(font(10, weight=700 if (special or cur == today or cur == self.selected_date) else 600))
            p.drawText(cell.adjusted(0, -1, 0, -1), Qt.AlignCenter, str(d))
        p.end()


class YearPage(QWidget):
    YEAR = 2027

    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.win = win
        self.cards: list[MonthCard] = []
        self.day_map: dict[date, DayPlan] = {}
        self.selected_date: date = date(self.YEAR, 1, 1)
        self._cols = 0
        self._built = False
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.host = QWidget()
        self.host.setAttribute(Qt.WA_TranslucentBackground, True)
        self.grid = QGridLayout(self.host)
        self.grid.setContentsMargins(28, TOPBAR_H + 16, 28, 32)
        self.grid.setHorizontalSpacing(12)
        self.grid.setVerticalSpacing(12)
        self.scroll.setWidget(self.host)
        style_transparent_scroll(self.scroll, self.host)
        root.addWidget(self.scroll, 1)

        self.header_w = QWidget()
        self.header_w.setAttribute(Qt.WA_TranslucentBackground, True)
        hl = QVBoxLayout(self.header_w)
        hl.setContentsMargins(0, 0, 0, 4)
        hl.setSpacing(2)
        k = QLabel("YEAR IN PICTURES · 2027")
        k.setProperty("role", "kicker")
        t = QLabel("年度日历：一整年的换壁纸计划")
        t.setProperty("role", "pageTitle")
        sub = QLabel("点任意日期查看那天换什么壁纸；彩色日期是节日、节气或纪念日，小圆点颜色对应壁纸包。")
        sub.setProperty("role", "muted")
        sub.setStyleSheet("font-size: 12.5px; font-weight: 600;")
        hl.addWidget(k)
        hl.addWidget(t)
        hl.addWidget(sub)

        # 选中日期详情条：让日历真正能用
        self.detail_card = GlassFrame(20)
        self.detail_card.setAttribute(Qt.WA_TranslucentBackground, True)
        dl = QHBoxLayout(self.detail_card)
        dl.setContentsMargins(16, 10, 14, 10)
        dl.setSpacing(12)
        self.det_date = QLabel("")
        self.det_date.setStyleSheet("font-size: 17px; font-weight: 700;")
        self.det_date.setMinimumWidth(146)
        dl.addWidget(self.det_date)
        mid = QVBoxLayout()
        mid.setSpacing(2)
        self.det_title = QLabel("")
        self.det_title.setStyleSheet("font-size: 13px; font-weight: 700;")
        self.det_sub = QLabel("")
        self.det_sub.setProperty("role", "muted")
        self.det_sub.setStyleSheet("font-size: 11.5px; font-weight: 600;")
        self.det_sub.setWordWrap(True)
        mid.addWidget(self.det_title)
        mid.addWidget(self.det_sub)
        dl.addLayout(mid, 1)
        self.look_btn = QPushButton("在排期中查看")
        self.look_btn.setObjectName("ghostBtn")
        self.look_btn.setFixedHeight(32)
        self.look_btn.setCursor(Qt.PointingHandCursor)
        self.look_btn.clicked.connect(self._goto_schedule)
        self.apply_btn = QPushButton("设为桌面壁纸")
        self.apply_btn.setObjectName("primaryBtn")
        self.apply_btn.setFixedHeight(32)
        self.apply_btn.setCursor(Qt.PointingHandCursor)
        self.apply_btn.clicked.connect(self._apply_selected)
        dl.addWidget(self.look_btn)
        dl.addWidget(self.apply_btn)

        try:
            self.scroll.verticalScrollBar().valueChanged.connect(self.win.notify_glass)
        except Exception:
            pass

    def rebuild(self) -> None:
        for card in self.cards:
            self.grid.removeWidget(card)
            card.deleteLater()
        self.cards = []
        year = self.YEAR
        try:
            plans = self.win.year_plans(year)
        except Exception:
            return
        self.day_map = {p.date: p for p in plans}
        for m in range(1, 13):
            card = MonthCard(year, m, self.day_map, self.win.packs)
            card.on_day_clicked = self.select_date
            card.selected_date = self.selected_date
            self.cards.append(card)
        self._built = True
        self._reflow(force=True)
        self.refresh_detail()
        self.scroll.verticalScrollBar().setValue(0)

    def _calc_cols(self) -> int:
        w = max(360, self.width())
        if w >= 1120:
            return 4
        if w >= 860:
            return 3
        if w >= 590:
            return 2
        return 1

    def _reflow(self, force: bool = False) -> None:
        cols = self._calc_cols()
        if not force and cols == self._cols:
            return
        for card in self.cards:
            self.grid.removeWidget(card)
        self.grid.removeWidget(self.header_w)
        self.grid.removeWidget(self.detail_card)
        for c in range(8):
            self.grid.setColumnStretch(c, 0)
        self.grid.addWidget(self.header_w, 0, 0, 1, cols)
        self.grid.addWidget(self.detail_card, 1, 0, 1, cols)
        for i, card in enumerate(self.cards):
            self.grid.addWidget(card, 2 + i // cols, i % cols)
        for c in range(cols):
            self.grid.setColumnStretch(c, 1)
        self._cols = cols

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._built:
            self._reflow()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._built:
            self._reflow()

    def select_date(self, d: date) -> None:
        self.selected_date = d
        for card in self.cards:
            card.selected_date = d
            card.update()
        self.refresh_detail()

    def refresh_detail(self) -> None:
        d = self.selected_date
        plan = self.day_map.get(d)
        if plan is None:
            self.det_date.setText(f"{d.month} 月 {d.day} 日")
            self.det_title.setText("这一天还没有排期")
            self.det_sub.setText("")
            self.apply_btn.setEnabled(False)
            return
        self.apply_btn.setEnabled(True)
        self.det_date.setText(f"{d.month} 月 {d.day} 日 · {plan.weekday_cn}")
        pack = self.win.packs.get(plan.pack)
        theme = pack.title if pack else plan.pack
        kind = "特殊日" if plan.is_special else ("今日专属" if plan.trigger == "daily" else "年度轮换")
        match = self.win.pick_wallpaper_for_plan(plan)
        if match:
            self.apply_btn.setEnabled(True)
            self.apply_btn.setText("设为桌面壁纸")
            self.det_title.setText(f"{plan.label}　→　{match.title}　·　{kind}")
        else:
            self.apply_btn.setEnabled(False)
            self.apply_btn.setText("暂无匹配 WE 壁纸")
            self.det_title.setText(f"{plan.label}　→　{theme}　·　还没装匹配的 Wallpaper Engine 壁纸")
        parts = []
        if plan.lunar_text:
            parts.append(plan.lunar_text)
        if plan.term:
            parts.append(plan.term)
        if plan.message:
            parts.append(plan.message)
        if match:
            parts.append(f"当天将让 Wallpaper Engine 应用「{match.title}」")
        elif plan.pack in VALID_CATS:
            parts.append(f"去壁纸库挑一张「{theme}」工坊壁纸并订阅安装后再试")
        self.det_sub.setText(" · ".join(parts) if parts else "按年度轮换自动换壁纸")

    def _apply_selected(self) -> None:
        plan = self.day_map.get(self.selected_date)
        if not plan:
            return
        match = self.win.pick_wallpaper_for_plan(plan)
        if not match:
            self.win.show_toast("这天还没有已安装且匹配主题的 Wallpaper Engine 壁纸，去壁纸库挑一张并订阅后再试", 5200)
            return
        self.win.apply_wallpaper_item(match.id)

    def _goto_schedule(self) -> None:
        d = self.selected_date
        self.win.switch_page(1)
        QTimer.singleShot(300, lambda: self.win.schedule.goto_date(d))

    def refresh_theme(self) -> None:
        self.host.update()
        self.scroll.viewport().update()
        self.detail_card.update()
        for card in self.cards:
            card.update()


# ============================ 缩小态 ============================


class MiniHeader(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        self._offset: QPoint | None = None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._offset = event.globalPosition().toPoint() - self.win.frameGeometry().topLeft()
            self.win.start_mini_drag()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._offset is not None and event.buttons() & Qt.LeftButton:
            self.win.mini_drag_moved()
            self.win.move(event.globalPosition().toPoint() - self._offset)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        was = self._offset is not None
        self._offset = None
        super().mouseReleaseEvent(event)
        if was:
            self.win.finish_mini_drag()


class MiniView(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        self._offset: QPoint | None = None
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(4)

        self.header = MiniHeader(win)
        self.header.setFixedHeight(28)
        hl = QHBoxLayout(self.header)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(6)
        logo = QLabel()
        logo.setPixmap(logo_pixmap(24))
        logo.setFixedSize(24, 24)
        name = QLabel("壁纸日历")
        name.setStyleSheet("font-size: 12px; font-weight: 700;")
        hl.addWidget(logo)
        hl.addWidget(name)
        hl.addStretch(1)
        self.theme_btn = QPushButton()
        self.theme_btn.setObjectName("iconBtn")
        self.theme_btn.setFixedSize(28, 28)
        self.theme_btn.setStyleSheet("QPushButton#iconBtn { border-radius: 14px; }")
        self.theme_btn.setIcon(make_glyph("sun", 16))
        self.theme_btn.setIconSize(QSize(15, 15))
        self.theme_btn.setCursor(Qt.PointingHandCursor)
        self.theme_btn.setToolTip("切换深色 / 浅色")
        self.theme_btn.clicked.connect(self.win.toggle_theme)
        hl.addWidget(self.theme_btn)
        self.expand_btn = QPushButton()
        self.expand_btn.setObjectName("iconBtn")
        self.expand_btn.setFixedSize(28, 28)
        self.expand_btn.setStyleSheet("QPushButton#iconBtn { border-radius: 14px; }")
        self.expand_btn.setIcon(make_glyph("expand", 18))
        self.expand_btn.setIconSize(QSize(17, 17))
        self.expand_btn.setCursor(Qt.PointingHandCursor)
        self.expand_btn.setToolTip("放大回主界面")
        self.expand_btn.clicked.connect(self.win.expand_from_mini)
        self.close_btn = QPushButton()
        self.close_btn.setObjectName("closeBtn")
        self.close_btn.setFixedSize(28, 28)
        self.close_btn.setStyleSheet("QPushButton#closeBtn { border-radius: 14px; }")
        self.close_btn.setIcon(make_glyph("close", 14))
        self.close_btn.setIconSize(QSize(14, 14))
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.clicked.connect(self.win.close)
        hl.addWidget(self.expand_btn)
        hl.addWidget(self.close_btn)
        root.addWidget(self.header)

        # 一级状态行：紧贴顶部导航栏下方，左侧状态 + 右侧「贴合」胶囊（不挤压头部按钮）
        self.status_row = QWidget()
        self.status_row.setAttribute(Qt.WA_TranslucentBackground, True)
        self.status_row.setFixedHeight(22)
        srl = QHBoxLayout(self.status_row)
        srl.setContentsMargins(2, 0, 0, 0)
        srl.setSpacing(6)
        self.status_lbl = QLabel("Wallpaper Engine 已连接")
        self.status_lbl.setProperty("role", "muted")
        self.status_lbl.setStyleSheet("font-size: 10px; font-weight: 600;")
        srl.addWidget(self.status_lbl)
        srl.addStretch(1)
        self.attach_btn = QPushButton("贴合")
        self.attach_btn.setObjectName("miniBtn")
        self.attach_btn.setFixedHeight(21)
        self.attach_btn.setMinimumWidth(42)
        self.attach_btn.setStyleSheet(
            "QPushButton#miniBtn { padding: 0 10px; font-size: 10px; font-weight: 700; border-radius: 10px; min-height: 0; }"
        )
        self.attach_btn.setCursor(Qt.PointingHandCursor)
        self.attach_btn.setToolTip("重新贴合到 Wallpaper Engine 窗口旁边")
        self.attach_btn.clicked.connect(self.win.attach_to_we)
        self.attach_btn.hide()
        srl.addWidget(self.attach_btn)
        root.addWidget(self.status_row)

        self.time_lbl = QLabel("")
        self.time_lbl.setStyleSheet('font-family: "Segoe UI"; font-size: 35px; font-weight: 600; letter-spacing: 1px;')
        self.date_lbl = QLabel("")
        self.date_lbl.setProperty("role", "muted")
        self.date_lbl.setStyleSheet("font-size: 11px; font-weight: 600;")
        root.addWidget(self.time_lbl)
        root.addWidget(self.date_lbl)

        self.today_card = GlassFrame(18)
        tl = QVBoxLayout(self.today_card)
        tl.setContentsMargins(7, 7, 7, 7)
        tl.setSpacing(4)
        self.today_thumb = ThumbWidget(radius=12)
        self.today_thumb.setFixedHeight(72)
        tl.addWidget(self.today_thumb)
        self.today_title = QLabel("今日安排")
        self.today_title.setStyleSheet("font-size: 11px; font-weight: 700;")
        self.today_msg = QLabel("")
        self.today_msg.setProperty("role", "muted")
        self.today_msg.setStyleSheet("font-size: 10px; font-weight: 600;")
        self.today_msg.setWordWrap(True)
        self.today_msg.setFixedHeight(26)
        tl.addWidget(self.today_title)
        tl.addWidget(self.today_msg)
        root.addWidget(self.today_card)

        footer = QHBoxLayout()
        footer.setSpacing(6)
        self.game_btn = QPushButton(" 游戏模式")
        self.game_btn.setObjectName("miniBtn")
        self.game_btn.setIcon(make_glyph("gamepad", 17))
        self.game_btn.setIconSize(QSize(17, 17))
        self.game_btn.setCursor(Qt.PointingHandCursor)
        self.game_btn.setToolTip("进一步降低占用，暂停跟随并收进托盘")
        self.game_btn.clicked.connect(self.win.enter_game_mode)
        footer.addWidget(self.game_btn, 1)
        root.addLayout(footer)
        root.addStretch(1)

    def refresh_clock(self) -> None:
        now = datetime.now()
        self.time_lbl.setText(now.strftime("%H:%M"))
        self.date_lbl.setText(f"{now.month} 月 {now.day} 日 · 周{'一二三四五六日'[now.weekday()]} · {self.win.today_lunar_text()}")

    def set_today(self, title: str, msg: str, thumb: Path | None) -> None:
        self.today_title.setText(title)
        self.today_msg.setText(msg)
        self.today_thumb.path = thumb
        self.today_thumb.pix = QPixmap(str(thumb)) if thumb and thumb.is_file() else QPixmap()
        self.today_thumb.update()

    def refresh_theme(self) -> None:
        self.expand_btn.setIcon(make_glyph("expand", 18))
        self.close_btn.setIcon(make_glyph("close", 14))
        self.game_btn.setIcon(make_glyph("gamepad", 17))
        self.theme_btn.setIcon(make_glyph("sun" if THEME["mode"] == "dark" else "moon", 16))
        self.theme_btn.setIconSize(QSize(15, 15))
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._offset = event.globalPosition().toPoint() - self.win.frameGeometry().topLeft()
            self.win.start_mini_drag()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._offset is not None and event.buttons() & Qt.LeftButton:
            self.win.mini_drag_moved()
            self.win.move(event.globalPosition().toPoint() - self._offset)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        was = self._offset is not None
        self._offset = None
        super().mouseReleaseEvent(event)
        if was:
            self.win.finish_mini_drag()


# ============================ 顶栏 / 预览 / 主窗口 ============================


class EggDialog(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setModal(True)
        self.setStyleSheet(app_qss())
        self.resize(380, 190)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(26, 24, 26, 20)
        lay.setSpacing(10)
        title = QLabel("要...坏掉惹`(*>﹏<*)′")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(f"font-size: 18px; font-weight: 700; color: {P()['qss_text']};")
        sub = QLabel("连续缩小 / 放大 10 次达成 · 歇一会儿再继续折腾壁纸吧")
        sub.setAlignment(Qt.AlignCenter)
        sub.setWordWrap(True)
        sub.setProperty("role", "muted")
        sub.setStyleSheet("font-size: 12px; font-weight: 600;")
        btn = QPushButton("好嘛")
        btn.setFixedSize(120, 32)
        btn.setStyleSheet(pill_style(True))
        btn.setCursor(Qt.PointingHandCursor)
        btn.clicked.connect(self.accept)
        lay.addStretch(1)
        lay.addWidget(title)
        lay.addWidget(sub)
        lay.addSpacing(4)
        lay.addWidget(btn, 0, Qt.AlignHCenter)
        lay.addStretch(1)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.6, 0.6, -0.6, -0.6)
        path = QPainterPath()
        path.addRoundedRect(rect, 24, 24)
        pal = P()
        grad = QLinearGradient(0, 0, 0, self.height())
        grad.setColorAt(0, QColor(pal["window1"]))
        grad.setColorAt(1, QColor(pal["window2"]))
        p.fillPath(path, grad)
        pen = QPen(pal["border"])
        pen.setWidthF(1.1)
        p.setPen(pen)
        p.drawPath(path)


class SnapshotLayer(QWidget):
    """轻量快照层：动画期间只画一张缓存图，不重排页面里的几百个控件。"""

    def __init__(self, parent: QWidget | None, pix: QPixmap):
        super().__init__(parent)
        self.pix = pix
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        draw_pix_fill(p, self.pix, QRectF(self.rect()))
        p.end()


class SlideStack(QWidget):
    """三页横向平移切换：用快照层平移，60fps 不重排，顶栏保持不动。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.pages: list[QWidget] = []
        self.index = 0
        self._group: QParallelAnimationGroup | None = None
        self._old: QWidget | None = None
        self._new: QWidget | None = None
        self._layers: list[SnapshotLayer] = []
        self._easing = bezier_ease(0.22, 1.0, 0.36, 1.0)
        self.on_frame = None

    def add_page(self, page: QWidget) -> None:
        page.setParent(self)
        self.pages.append(page)
        page.hide()
        if len(self.pages) == 1:
            page.setGeometry(self.rect())
            page.show()

    def _cleanup_layers(self) -> None:
        for layer in self._layers:
            layer.hide()
            layer.deleteLater()
        self._layers = []

    def _stop_anim(self, jump_to_end: bool = True) -> None:
        if self._group is not None:
            self._group.stop()
            self._group.deleteLater()
            self._group = None
        self._cleanup_layers()
        if self._old is not None:
            self._old.hide()
            self._old.setGeometry(0, 0, self.width(), self.height())
        if self._new is not None:
            self._new.setGeometry(0, 0, self.width(), self.height())
            self._new.show()
            self._new.raise_()
        if jump_to_end and self._new is not None and self._new in self.pages:
            self.index = self.pages.index(self._new)
        self._old = None
        self._new = None

    def set_index(self, idx: int, animate: bool = True) -> None:
        idx = max(0, min(len(self.pages) - 1, idx))
        if idx == self.index and self._group is None:
            return
        if self._group is not None:
            self._stop_anim(True)
        if idx == self.index:
            return
        old = self.pages[self.index]
        new = self.pages[idx]
        w = self.width()
        h = self.height()
        if not animate or w <= 0 or not self.isVisible():
            old.hide()
            new.setGeometry(0, 0, w, h)
            new.show()
            new.raise_()
            self.index = idx
            return

        direction = 1 if idx > self.index else -1
        # 1) 旧页面快照
        old.setGeometry(0, 0, w, h)
        old.show()
        old.raise_()
        old_pix = old.grab()
        # 2) 新页面在旧页面遮挡下完成布局，再抓快照（屏幕上不会闪一下）
        new.setGeometry(0, 0, w, h)
        new.show()
        new.ensurePolished()
        lay = new.layout()
        if lay is not None:
            lay.activate()
        old.raise_()
        app = QApplication.instance()
        if app is not None:
            app.processEvents(QEventLoop.ExcludeUserInputEvents)
        new_pix = new.grab()

        old.hide()
        new.hide()
        lbl_old = SnapshotLayer(self, old_pix)
        lbl_new = SnapshotLayer(self, new_pix)
        lbl_old.setGeometry(0, 0, w, h)
        lbl_new.setGeometry(direction * w, 0, w, h)
        lbl_old.show()
        lbl_new.show()
        self._layers = [lbl_old, lbl_new]

        a_old = QPropertyAnimation(lbl_old, b"pos", self)
        a_old.setDuration(260)
        a_old.setEasingCurve(self._easing)
        a_old.setStartValue(QPoint(0, 0))
        a_old.setEndValue(QPoint(-direction * w, 0))
        a_new = QPropertyAnimation(lbl_new, b"pos", self)
        a_new.setDuration(260)
        a_new.setEasingCurve(self._easing)
        a_new.setStartValue(QPoint(direction * w, 0))
        a_new.setEndValue(QPoint(0, 0))
        group = QParallelAnimationGroup(self)
        group.addAnimation(a_old)
        group.addAnimation(a_new)
        if callable(self.on_frame):
            a_old.valueChanged.connect(lambda _v: self.on_frame())
        self._old, self._new = old, new
        self._group = group
        self.index = idx
        group.finished.connect(self._on_anim_done)
        group.start()

    def _on_anim_done(self) -> None:
        old = self._old
        new = self._new
        if self._group is not None:
            self._group.deleteLater()
        self._group = None
        self._cleanup_layers()
        self._old = None
        self._new = None
        if old is not None:
            old.hide()
        if new is not None:
            new.setGeometry(0, 0, self.width(), self.height())
            new.show()
            new.raise_()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._group is not None:
            self._stop_anim(True)
        self._cleanup_layers()
        for i, page in enumerate(self.pages):
            page.setGeometry(0, 0, self.width(), self.height())
            if i == self.index:
                page.show()
            else:
                page.hide()


class TabButton(QPushButton):
    """自绘分段胶囊标签：选中态是柔和的半透明玻璃胶囊，不是白纸块。"""

    def __init__(self, text: str, win: "MainWindow"):
        super().__init__(text, win)
        self.win = win
        self.setObjectName("tabBtn")
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(28)
        self.setStyleSheet("QPushButton#tabBtn { background: transparent; border: 0; padding: 0; color: transparent; }")
        self._hover = False
        self.setAttribute(Qt.WA_Hover, True)

    def sizeHint(self) -> QSize:
        fm = QFontMetrics(font(12, bold=True))
        return QSize(fm.horizontalAdvance(self.text()) + 36, 28)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def enterEvent(self, event) -> None:
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        pal = P()
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        rad = r.height() / 2.0
        path = QPainterPath()
        path.addRoundedRect(r, rad, rad)
        if self.isChecked():
            grad = QLinearGradient(0, r.top(), 0, r.bottom())
            grad.setColorAt(0.0, pal["tab_active_from"])
            grad.setColorAt(1.0, pal["tab_active_to"])
            p.fillPath(path, grad)
            pen = QPen(pal["tab_active_border_c"])
            pen.setWidthF(1.0)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            # 选中胶囊的玻璃厚度：顶部镜面亮边 + 底部内反射
            dark = THEME["mode"] == "dark"
            p.setPen(QPen(QColor(255, 255, 255, 64 if dark else 170), 0.8))
            p.drawLine(QPointF(r.left() + rad * 0.9, r.top() + 1.0), QPointF(r.right() - rad * 0.9, r.top() + 1.0))
            refl = QLinearGradient(0, r.bottom() - 5, 0, r.bottom() - 1)
            refl.setColorAt(0.0, QColor(255, 255, 255, 0))
            refl.setColorAt(1.0, QColor(255, 255, 255, 14 if dark else 60))
            p.save()
            p.setClipPath(path)
            p.fillRect(QRectF(r.left(), r.bottom() - 5, r.width(), 4), refl)
            p.restore()
            fg = QColor(pal["tab_active_fg_c"])
        elif self._hover:
            p.fillPath(path, QColor(pal["tab_hover_c"]))
            fg = QColor(pal["tab_hover_fg_c"])
        else:
            fg = QColor(pal["tab_idle_fg"])
        p.setFont(font(12, bold=True))
        p.setPen(fg)
        p.drawText(self.rect(), Qt.AlignCenter, self.text())
        p.end()


class SearchBox(QFrame):
    """顶栏搜索：平时收成放大镜胶囊，鼠标移上去向右展开成半透明搜索框；有内容时保持展开。"""

    searchChanged = Signal(str)
    W_COLLAPSED = 36
    W_EXPANDED = 230

    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        self._expanded = False
        self.setFixedSize(self.W_COLLAPSED, 34)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_Hover, True)
        self.setMouseTracking(True)
        self.setToolTip("搜索壁纸：鼠标移上来或点放大镜展开")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(2)
        self.icon_btn = QPushButton()
        self.icon_btn.setFixedSize(28, 28)
        self.icon_btn.setCursor(Qt.PointingHandCursor)
        self.icon_btn.setFocusPolicy(Qt.NoFocus)
        self.icon_btn.setStyleSheet("QPushButton { background: transparent; border: 0; padding: 0; }")
        self.icon_btn.clicked.connect(self._on_icon_click)
        lay.addWidget(self.icon_btn, 0, Qt.AlignVCenter)

        self.edit = QLineEdit()
        self.edit.setFrame(False)
        self.edit.setFixedHeight(28)
        self.edit.setPlaceholderText("搜索壁纸、标签或类型…")
        self.edit.setAttribute(Qt.WA_TranslucentBackground, True)
        self.edit.setClearButtonEnabled(False)
        self.edit.installEventFilter(self)
        self.edit.textChanged.connect(self._on_text_changed)
        self.edit.returnPressed.connect(self._flush_search)
        lay.addWidget(self.edit, 1, Qt.AlignVCenter)

        self.clear_btn = QPushButton("×")
        self.clear_btn.setFixedSize(22, 22)
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.setFocusPolicy(Qt.NoFocus)
        self.clear_btn.setToolTip("清除搜索")
        self.clear_btn.clicked.connect(self.clear_search)
        lay.addWidget(self.clear_btn, 0, Qt.AlignVCenter)
        self.edit.hide()
        self.clear_btn.hide()

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(190)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._set_anim_width)
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(160)
        self._debounce.timeout.connect(self._flush_search)
        self._collapse_timer = QTimer(self)
        self._collapse_timer.setSingleShot(True)
        self._collapse_timer.setInterval(120)
        self._collapse_timer.timeout.connect(self._maybe_collapse)
        self.refresh_theme()

    def refresh_theme(self) -> None:
        c = P()
        self.icon_btn.setIcon(make_glyph("search", 17))
        self.edit.setStyleSheet(
            f"QLineEdit {{ background: transparent; border: 0; color: {c['qss_text']}; "
            f"font-size: 12px; font-weight: 600; padding: 0 2px; selection-background-color: {c['accent']}; "
            f"selection-color: #FFFFFF; }}"
        )
        pal = self.edit.palette()
        pal.setColor(QPalette.Text, QColor(c["text"]))
        pal.setColor(QPalette.PlaceholderText, QColor(c["faint"]))
        pal.setColor(QPalette.Highlight, QColor(c["accent"]))
        pal.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
        self.edit.setPalette(pal)
        self.clear_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; border: 0; padding: 0; color: {c['muted']}; "
            f"font-size: 16px; font-weight: 600; border-radius: 11px; }} "
            f"QPushButton:hover {{ background: {c['btn_hover']}; color: {c['qss_text']}; }}"
        )
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        c = P()
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        r = rect.height() / 2.0
        path = QPainterPath()
        path.addRoundedRect(rect, r, r)
        p.fillPath(path, QColor(c["chip_bg"]))
        # 胶囊上半部极淡漫反射，与顶栏玻璃材质一致
        dark = THEME["mode"] == "dark"
        p.save()
        p.setClipPath(path)
        sheen = QLinearGradient(0, rect.top(), 0, rect.top() + rect.height() * 0.6)
        sheen.setColorAt(0.0, QColor(255, 255, 255, 14 if dark else 64))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(QRectF(rect.left(), rect.top(), rect.width(), rect.height() * 0.6), sheen)
        p.restore()
        active = self._expanded or self.edit.hasFocus()
        border = QColor(c["accent"]) if active else QColor(c["chip_border"])
        if active:
            border.setAlpha(170)
        pen = QPen(border, 1.0)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.end()

    def _set_anim_width(self, v) -> None:
        self.setFixedWidth(max(self.W_COLLAPSED, int(round(float(v)))))
        self.update()

    def _animate_to(self, target: int) -> None:
        self._anim.stop()
        self._anim.setStartValue(self.width())
        self._anim.setEndValue(target)
        self._anim.start()

    def expand(self) -> None:
        if self._expanded:
            return
        self._expanded = True
        try:
            self.win.topbar.on_search_expanded(True)
        except Exception:
            pass
        self.edit.show()
        if self.edit.text():
            self.clear_btn.show()
        target = self.W_EXPANDED
        try:
            target = self.win.topbar.search_target_width()
        except Exception:
            pass
        self._animate_to(target)
        self.update()

    def collapse(self) -> None:
        if not self._expanded:
            return
        self._expanded = False
        self.edit.hide()
        self.clear_btn.hide()
        try:
            self.win.topbar.on_search_expanded(False)
        except Exception:
            pass
        self._animate_to(self.W_COLLAPSED)
        self.update()

    def _on_icon_click(self) -> None:
        if not self._expanded:
            self.expand()
        self.edit.setFocus()

    def enterEvent(self, event) -> None:
        if not self._expanded:
            self.expand()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._collapse_timer.start()
        super().leaveEvent(event)

    def _maybe_collapse(self) -> None:
        if not self._expanded:
            return
        inside = self.rect().contains(self.mapFromGlobal(QCursor.pos()))
        if inside or self.edit.hasFocus() or self.edit.text().strip():
            return
        self.collapse()

    def eventFilter(self, obj, event) -> bool:
        if obj is self.edit:
            if event.type() == QEvent.FocusOut:
                self._collapse_timer.start()
            elif event.type() == QEvent.KeyPress and event.key() == Qt.Key_Escape:
                if self.edit.text():
                    self.clear_search()
                else:
                    self.edit.clearFocus()
                    self.collapse()
                return True
        return super().eventFilter(obj, event)

    def _on_text_changed(self, text: str) -> None:
        self.clear_btn.setVisible(bool(text))
        if text and not self._expanded:
            self.expand()
        self._debounce.start()

    def _flush_search(self) -> None:
        if self._debounce.isActive():
            self._debounce.stop()
        self.searchChanged.emit(self.edit.text().strip())

    def clear_search(self) -> None:
        had_text = bool(self.edit.text())
        self.edit.blockSignals(True)
        self.edit.clear()
        self.edit.blockSignals(False)
        self.clear_btn.hide()
        if self._debounce.isActive():
            self._debounce.stop()
        if had_text:
            self.searchChanged.emit("")
        self.edit.clearFocus()
        if not self.underMouse():
            self.collapse()


class TopBar(QWidget):
    """固定悬浮的液态玻璃顶栏：背后内容滚动时做模糊透射，不跟着页面走。"""

    def __init__(self, win: "MainWindow"):
        super().__init__(win)
        self.win = win
        self._offset: QPoint | None = None
        self._backdrop: QPixmap | None = None
        self.setFixedHeight(TOPBAR_H)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 10, 16, 10)
        lay.setSpacing(8)
        logo = QLabel()
        logo.setPixmap(logo_pixmap(36))
        logo.setFixedSize(36, 36)
        lay.addWidget(logo)
        brand = QVBoxLayout()
        brand.setSpacing(0)
        name = QLabel("壁纸日历")
        name.setStyleSheet("font-size: 14px; font-weight: 700;")
        en = QLabel("WALLPAPER CALENDAR")
        en.setProperty("role", "kicker")
        en.setStyleSheet("font-size: 8px; font-weight: 700; letter-spacing: 1.25px;")
        brand.addWidget(name)
        brand.addWidget(en)
        lay.addLayout(brand)
        lay.addSpacing(12)

        self.tabs_wrap = QFrame()
        self.tabs_wrap.setObjectName("tabsWrap")
        self.tabs_wrap.setFixedHeight(36)
        tl = QHBoxLayout(self.tabs_wrap)
        tl.setContentsMargins(4, 4, 4, 4)
        tl.setSpacing(2)
        self.tab_btns: list[QPushButton] = []
        for idx, text in enumerate(("壁纸库", "日历排期", "年度日历")):
            b = TabButton(text, self.win)
            b.clicked.connect(lambda checked=False, i=idx: self.win.switch_page(i))
            tl.addWidget(b)
            self.tab_btns.append(b)
        self.tab_btns[0].setChecked(True)
        lay.addWidget(self.tabs_wrap)

        # 搜索：收起为放大镜，悬停向右展开，紧挨在「年度日历」右边
        self.search_box = SearchBox(self.win)
        self.search_box.searchChanged.connect(self.win.on_search_changed)
        lay.addWidget(self.search_box, 0, Qt.AlignVCenter)
        lay.addStretch(1)

        self.status_dot = QLabel()
        self.status_dot.setFixedSize(8, 8)
        self.status_text = QLabel("Wallpaper Engine 检测中")
        self.status_text.setStyleSheet("font-size: 11px; font-weight: 700;")
        status_wrap = QFrame()
        status_wrap.setObjectName("statusWrap")
        status_wrap.setFixedHeight(34)
        self.status_wrap = status_wrap
        sl = QHBoxLayout(status_wrap)
        sl.setContentsMargins(12, 0, 13, 0)
        sl.setSpacing(6)
        sl.addWidget(self.status_dot)
        sl.addWidget(self.status_text)
        lay.addWidget(status_wrap)
        lay.addSpacing(2)

        self.settings_btn = QPushButton()
        self.settings_btn.setObjectName("iconBtn")
        self.settings_btn.setFixedSize(34, 34)
        self.settings_btn.setIconSize(QSize(19, 19))
        self.settings_btn.setCheckable(True)
        self.settings_btn.setCursor(Qt.PointingHandCursor)
        self.settings_btn.setToolTip("外观与设置：透明度、光晕、毛玻璃、动效")
        self.settings_btn.clicked.connect(self.win.toggle_settings_panel)
        lay.addWidget(self.settings_btn)

        self.mini_btn = QPushButton()
        self.mini_btn.setObjectName("iconBtn")
        self.mini_btn.setFixedSize(34, 34)
        self.mini_btn.setIconSize(QSize(19, 19))
        self.mini_btn.setCursor(Qt.PointingHandCursor)
        self.mini_btn.setToolTip("缩小为伴随面板，贴到 Wallpaper Engine 旁边")
        self.mini_btn.clicked.connect(lambda: self.win.shrink_to_mini())
        lay.addWidget(self.mini_btn)

        self.close_btn = QPushButton()
        self.close_btn.setObjectName("closeBtn")
        self.close_btn.setFixedSize(34, 34)
        self.close_btn.setIconSize(QSize(16, 16))
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.setToolTip("关闭")
        self.close_btn.clicked.connect(self.win.close)
        lay.addWidget(self.close_btn)
        self.refresh_theme()

    def set_backdrop(self, pix: QPixmap | None) -> None:
        self._backdrop = pix
        self.update()

    def set_onboarding(self, active: bool) -> None:
        """首次引导时只保留品牌与关闭按钮；进入主界面后恢复全部顶栏控件。"""
        self._onboarding = bool(active)
        widgets = [self.tabs_wrap, self.search_box, self.status_wrap, self.settings_btn, self.mini_btn]
        for w in widgets:
            w.setVisible(not active)
        if not active:
            self._status_hidden_for_search = False
            self.status_wrap.show()
        self.update()

    def search_target_width(self) -> int:
        w = self.width()
        if w < 840:
            return 196
        return SearchBox.W_EXPANDED

    def on_search_expanded(self, expanded: bool) -> None:
        """中等宽度窗口展开搜索时，临时收起右侧连接状态胶囊，把空间让给输入框。"""
        if expanded:
            if self.width() < 1120:
                self._status_hidden_for_search = True
                self.status_wrap.hide()
        elif getattr(self, "_status_hidden_for_search", False):
            def restore() -> None:
                box = getattr(self, "search_box", None)
                if box is not None and box._expanded:
                    return
                self._status_hidden_for_search = False
                self.status_wrap.show()
            QTimer.singleShot(210, restore)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        box = getattr(self, "search_box", None)
        if box is not None and getattr(box, "_expanded", False):
            self.on_search_expanded(True)

    def refresh_theme(self) -> None:
        self.settings_btn.setIcon(make_glyph("settings", 19))
        self.mini_btn.setIcon(make_glyph("minimize", 21))
        self.close_btn.setIcon(make_glyph("close", 16))
        self.search_box.refresh_theme()
        c = P()
        self.tabs_wrap.setStyleSheet(
            f"QFrame#tabsWrap {{ background: {c['tabs_bg']}; border: 1px solid {c['tabs_border']}; border-radius: 18px; }}"
        )
        for b in getattr(self, "tab_btns", []):
            b.update()
        if getattr(self, "status_wrap", None) is not None:
            self.status_wrap.setStyleSheet(
                f"QFrame#statusWrap {{ background: {c['chip_bg'].name(QColor.HexArgb)}; border: 1px solid {c['chip_border'].name(QColor.HexArgb)}; border-radius: 17px; }}"
            )
        self.update()

    def set_status(self, text: str, ok: bool) -> None:
        color = P()["ok"] if ok else P()["faint"]
        self.status_dot.setStyleSheet(f"background: {color}; border-radius: 4px;")
        self.status_text.setText(text)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        w, h = self.width(), self.height()
        r = 22.0
        clip = QPainterPath()
        clip.moveTo(r, 0)
        clip.lineTo(w - r, 0)
        clip.quadTo(w, 0, w, r)
        clip.lineTo(w, h)
        clip.lineTo(0, h)
        clip.lineTo(0, r)
        clip.quadTo(0, 0, r, 0)
        clip.closeSubpath()
        p.setClipPath(clip)
        # 1) 背后内容的高度模糊透射（抓图缩小再放大，形成真实毛玻璃）；
        # 透射与底边透镜环带都随「液态折射强度」淡出，为 0 时顶栏是扁平实色条
        rf = max(0.0, min(1.0, float(APPEARANCE.get("refraction", 100)) / 100.0))
        has_backdrop = self._backdrop is not None and not self._backdrop.isNull()
        if has_backdrop and rf > 0.003:
            draw_pix_fill(p, self._backdrop, QRectF(0, 0, w, h), rf)
            # 底边透镜环带：从顶栏下滚过的内容被"玻璃厚度"放大弯折，
            # 纵向放大、横向不变，像一块厚玻璃的底边在折射光线
            bw = 9.0
            band = QRectF(0, h - bw, w, bw)
            p.save()
            p.setClipRect(band)
            p.setRenderHint(QPainter.SmoothPixmapTransform, True)
            mag = 1.0 + 0.35 * rf
            src = QRectF(0, h - bw / mag, w, bw / mag)
            p.drawPixmap(band, self._backdrop, src)
            p.restore()
        c = P()
        dark = THEME["mode"] == "dark"
        # 2) 本体染色：扁平实色 ↔ 玻璃渐变连续插值（深色石墨 / 浅色雾白）
        flat_top = c["flat_top"]
        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, _mix_color(flat_top, c["glass_top"], rf))
        grad.setColorAt(0.55, _mix_color(flat_top, c["glass_bottom"].lighter(104) if dark else c["glass_bottom"], rf))
        grad.setColorAt(1.0, _mix_color(flat_top, c["glass_bottom"], rf))
        p.fillRect(QRectF(0, 0, w, h), grad)
        # 3) 顶部漫反射 / 4) 底边内反射 / 5) 顶部镜面亮边：均随强度缩放，扁平时只留底部细分隔线
        sheen_a = int((24 if dark else 92) * rf)
        if sheen_a > 0:
            sheen = QLinearGradient(0, 0, 0, h * 0.55)
            sheen.setColorAt(0.0, QColor(255, 255, 255, sheen_a))
            sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(QRectF(0, 0, w, h * 0.55), sheen)
        refl_a = int((10 if dark else 36) * rf)
        if refl_a > 0:
            refl = QLinearGradient(0, h - 8, 0, h - 1)
            refl.setColorAt(0.0, QColor(255, 255, 255, 0))
            refl.setColorAt(1.0, QColor(255, 255, 255, refl_a))
            p.fillRect(QRectF(0, h - 8, w, 7), refl)
        rim_a = int((66 if dark else 160) * rf)
        if rim_a > 2:
            hi = QLinearGradient(0, 0, w, 0)
            hi.setColorAt(0.0, QColor(255, 255, 255, int(rim_a * 0.3)))
            hi.setColorAt(0.35, QColor(255, 255, 255, rim_a))
            hi.setColorAt(0.65, QColor(255, 255, 255, rim_a))
            hi.setColorAt(1.0, QColor(255, 255, 255, int(rim_a * 0.3)))
            p.setPen(QPen(QBrush(hi), 1.0))
            p.drawLine(QPointF(r + 8, 1.1), QPointF(w - r - 8, 1.1))
        p.setPen(QPen(c["glass_line"], 1.0))
        p.drawLine(QPointF(0, h - 0.5), QPointF(w, h - 0.5))
        p.end()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._offset = event.globalPosition().toPoint() - self.win.frameGeometry().topLeft()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._offset is not None and event.buttons() & Qt.LeftButton:
            self.win.begin_window_move()
            self.win.move(event.globalPosition().toPoint() - self._offset)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        self._offset = None
        self.win.notify_glass()
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.win.expand_from_mini()


class PreviewDialog(QDialog):
    def __init__(self, win: "MainWindow", item: CardItem):
        super().__init__(win)
        self.win = win
        self.item = item
        self.player = None
        self.sink = None
        self._last_frame_t = 0.0
        self.setWindowTitle(item.title)
        self.setModal(True)
        self.resize(920, 620)
        self.setStyleSheet(app_qss())
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(10)
        title = QLabel(item.title)
        title.setStyleSheet("font-size: 17px; font-weight: 700;")
        lay.addWidget(title)
        self.media = QLabel()
        self.media.setAlignment(Qt.AlignCenter)
        self.media.setMinimumSize(760, 430)
        self.media.setStyleSheet(f"background: {P()['input_bg']}; border: 1px solid {P()['panel_border'].name(QColor.HexArgb)}; border-radius: 16px; font-size: 12.5px; font-weight: 600; color: {P()['muted']};")
        lay.addWidget(self.media, 1)
        self.player = None
        self.sink = None
        if item.file and Path(item.file).is_file():
            if Path(item.file).suffix.lower() in VIDEO_EXTS:
                # 只展示视频首帧：实时播放交给 Wallpaper Engine，避免预览占用过高
                pix = cache_video_thumb(Path(item.file))
                if not pix.isNull():
                    pix = pix.scaled(880, 500, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            else:
                pix = QPixmap(str(item.file))
            if not pix.isNull():
                self._orig_pix = pix
                self._update_pix()
            elif item.online:
                self.media.setText("这张工坊推荐暂无本地预览图\n点下方「去 Steam 订阅」查看真实壁纸")
        elif item.online:
            self.media.setText("这张工坊推荐暂无本地预览图\n点下方「去 Steam 订阅」查看真实壁纸")

        foot = QHBoxLayout()
        foot.setSpacing(8)
        info = QLabel(meta_text(item))
        info.setProperty("role", "muted")
        info.setStyleSheet("font-size: 11.5px; font-weight: 600;")
        foot.addWidget(info, 1)
        self.play_btn = None
        is_video = item.type == "video"
        if is_video and not item.online:
            note = QLabel("动态壁纸由 Wallpaper Engine 实时播放")
            note.setProperty("role", "muted")
            note.setStyleSheet("font-size: 11.5px; font-weight: 600;")
            foot.addWidget(note)
        if item.online:
            self.apply_btn = QPushButton("去 Steam 订阅")
            self.apply_btn.setFixedHeight(32)
            self.apply_btn.setStyleSheet(pill_style(True))
            self.apply_btn.setCursor(Qt.PointingHandCursor)
            self.apply_btn.clicked.connect(self._open_workshop)
            foot.addWidget(self.apply_btn)
        elif item.we_entry is not None or (item.upload and item.file and Path(item.file).is_file()):
            self.apply_btn = QPushButton("设为桌面壁纸")
            self.apply_btn.setFixedHeight(32)
            self.apply_btn.setStyleSheet(pill_style(True))
            self.apply_btn.setCursor(Qt.PointingHandCursor)
            self.apply_btn.clicked.connect(self._apply)
            foot.addWidget(self.apply_btn)
        close_btn = QPushButton("关闭")
        close_btn.setFixedHeight(32)
        close_btn.setStyleSheet(pill_style(False))
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(self.accept)
        foot.addWidget(close_btn)
        lay.addLayout(foot)

    def _toggle_play(self) -> None:
        if self.player is None:
            return
        try:
            if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
                self.player.pause()
                self.play_btn.setText("继续")
            else:
                self.player.play()
                self.play_btn.setText("暂停")
        except Exception:
            pass

    def _on_video_frame(self, frame) -> None:
        try:
            if not frame.isValid():
                return
            now = time.monotonic()
            if now - self._last_frame_t < 0.025:
                return
            self._last_frame_t = now
            img = frame.toImage()
            if img.isNull():
                return
            self._orig_pix = QPixmap.fromImage(img)
            self._update_pix()
        except Exception:
            pass

    def _update_pix(self) -> None:
        pix = getattr(self, "_orig_pix", QPixmap())
        if pix.isNull():
            return
        target = self.media.size() - QSize(4, 4)
        self.media.setPixmap(pix.scaled(target, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_pix()

    def _open_workshop(self) -> None:
        self.win.open_workshop_item(self.item)

    def _apply(self) -> None:
        self.win.apply_wallpaper_item(self.item.id)
        self.accept()

    def closeEvent(self, event) -> None:
        if self.player is not None:
            try:
                self.player.stop()
                if self.sink is not None:
                    self.sink.videoFrameChanged.disconnect(self._on_video_frame)
            except Exception:
                pass
        super().closeEvent(event)


class ToggleSwitch(QAbstractButton):
    """圆润的胶囊开关，带 150ms 弹性滑动。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(42, 24)
        self.setCursor(Qt.PointingHandCursor)
        self._offset = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._set_offset)
        self.toggled.connect(self._animate)

    def _set_offset(self, v) -> None:
        self._offset = float(v)
        self.update()

    def _animate(self, checked: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._offset)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def set_checked_quiet(self, checked: bool) -> None:
        self.blockSignals(True)
        self.setChecked(checked)
        self.blockSignals(False)
        self._offset = 1.0 if checked else 0.0
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        c = P()
        track = QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0)
        path = QPainterPath()
        path.addRoundedRect(track, track.height() / 2.0, track.height() / 2.0)
        if self.isChecked():
            p.fillPath(path, QColor(c["accent"]))
        else:
            p.fillPath(path, QColor(c["chip_bg"]))
            p.setPen(QPen(QColor(c["chip_border"]), 1.0))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
        d = 18.0
        x = 3.0 + (self.width() - 6.0 - d) * self._offset
        knob = QRectF(x, 3.0, d, d)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 30))
        p.drawEllipse(knob.translated(0.0, 1.0))
        p.setBrush(QColor(255, 255, 255, 250))
        p.drawEllipse(knob)
        # 旋钮发丝描边 + 顶部小高光，像一颗磨砂玻璃珠
        p.setPen(QPen(QColor(0, 0, 0, 18), 0.8))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(knob)
        p.setPen(QPen(QColor(255, 255, 255, 160), 1.0))
        p.drawArc(QRectF(knob.left() + 3, knob.top() + 2.5, d - 6, d - 6), 30 * 16, 120 * 16)
        p.end()


class SettingsPanel(GlassFrame):
    """齿轮设置浮层：主题、整体透明度、背景光晕、毛玻璃柔化与动效，全部实时生效并自动保存。"""

    def __init__(self, win: "MainWindow"):
        super().__init__(22, parent=win)
        self.win = win
        self.setObjectName("settingsPanel")
        self.setFixedWidth(340)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 15, 18, 14)
        lay.setSpacing(9)
        self._body_labels: list[QLabel] = []

        head = QHBoxLayout()
        head.setSpacing(8)
        title = QLabel("外观与设置")
        title.setStyleSheet("font-size: 15px; font-weight: 700;")
        head.addWidget(title)
        head.addStretch(1)
        self.reset_btn = QPushButton("恢复默认")
        self.reset_btn.setObjectName("linkBtn")
        self.reset_btn.setCursor(Qt.PointingHandCursor)
        self.reset_btn.clicked.connect(self._reset)
        head.addWidget(self.reset_btn)
        lay.addLayout(head)

        sub = QLabel("实时生效并自动保存，不会影响 Wallpaper Engine 或新增后台进程。")
        sub.setProperty("role", "muted")
        sub.setWordWrap(True)
        sub.setStyleSheet("font-size: 11.5px; font-weight: 600;")
        lay.addWidget(sub)
        lay.addWidget(self._divider())

        theme_row = QHBoxLayout()
        theme_row.setSpacing(8)
        tl = QLabel("界面主题")
        tl.setStyleSheet("font-size: 12.5px; font-weight: 600;")
        self._body_labels.append(tl)
        theme_row.addWidget(tl)
        theme_row.addStretch(1)
        self.dark_btn = QPushButton("深色")
        self.dark_btn.setObjectName("segBtn")
        self.dark_btn.setCheckable(True)
        self.dark_btn.setCursor(Qt.PointingHandCursor)
        self.dark_btn.clicked.connect(lambda: self.win.set_theme_mode("dark"))
        self.light_btn = QPushButton("浅色")
        self.light_btn.setObjectName("segBtn")
        self.light_btn.setCheckable(True)
        self.light_btn.setCursor(Qt.PointingHandCursor)
        self.light_btn.clicked.connect(lambda: self.win.set_theme_mode("light"))
        theme_row.addWidget(self.dark_btn)
        theme_row.addWidget(self.light_btn)
        lay.addLayout(theme_row)

        self.sliders: dict[str, QSlider] = {}
        self.value_labels: dict[str, QLabel] = {}
        self.formats: dict[str, object] = {}
        self._add_slider(
            lay, "整体透明度", "transparency", 0, 55,
            lambda v: f"{int(v)}%",
            "0% 为当前实色磨砂玻璃，越高越清透，能看到桌面；滚轮/拖动实时预览",
            self._fmt_pct,
        )
        self._add_slider(
            lay, "背景光晕", "glow", 0, 100,
            lambda v: f"{int(v)}%",
            "调整底色里冷灰 / 暖灰空气光的浓度",
            self._fmt_pct,
        )
        self._add_slider(
            lay, "毛玻璃柔化", "blur", 0, 100,
            lambda v: f"{int(v)}%",
            "调整顶栏透射内容的模糊柔化程度，越高越朦胧",
            self._fmt_pct,
        )
        self._add_slider(
            lay, "液态折射强度", "refraction", 0, 100,
            lambda v: f"{int(v)}%",
            "控制整体材质风格：0% 为完全扁平（Win11 式实色卡片 + 轻阴影），100% 为完整液态玻璃折射；中间连续过渡",
            self._fmt_pct,
        )

        anim_row = QHBoxLayout()
        anim_row.setSpacing(10)
        al = QVBoxLayout()
        al.setSpacing(1)
        anim_title = QLabel("页面与提示动效")
        anim_title.setStyleSheet("font-size: 12.5px; font-weight: 600;")
        self._body_labels.append(anim_title)
        anim_sub = QLabel("关闭后页面切换与顶栏提示改为即时显示")
        anim_sub.setProperty("role", "muted")
        anim_sub.setStyleSheet("font-size: 11px; font-weight: 600;")
        al.addWidget(anim_title)
        al.addWidget(anim_sub)
        anim_row.addLayout(al, 1)
        self.anim_switch = ToggleSwitch()
        self.anim_switch.toggled.connect(lambda checked: self.win.set_pref("animations", bool(checked)))
        anim_row.addWidget(self.anim_switch, 0, Qt.AlignVCenter)
        lay.addLayout(anim_row)

        lay.addWidget(self._divider())

        self.preset_btn = QPushButton("重新套用推荐壁纸预设")
        self.preset_btn.setObjectName("ghostBtn")
        self.preset_btn.setFixedHeight(33)
        self.preset_btn.setCursor(Qt.PointingHandCursor)
        self.preset_btn.setToolTip("按你已安装的 Wallpaper Engine 壁纸重新排好节日与季节，缺失的类目自动跳过")
        self.preset_btn.clicked.connect(self.win.reapply_preset_from_settings)
        lay.addWidget(self.preset_btn)

        hint = QLabel("双击壁纸卡片直接换桌面；右键可设为壁纸、预览、归类或删除。")
        hint.setProperty("role", "muted")
        hint.setWordWrap(True)
        hint.setStyleSheet("font-size: 11px; font-weight: 600;")
        lay.addWidget(hint)
        self.refresh_theme()

    @staticmethod
    def _fmt_pct(v) -> str:
        return f"{int(v)}%"

    def _divider(self) -> QFrame:
        line = QFrame()
        line.setFixedHeight(1)
        line.setObjectName("setDivider")
        return line

    def _add_slider(self, lay: QVBoxLayout, title: str, key: str, mn: int, mx: int, fmt, tip: str, _fmt) -> None:
        row = QVBoxLayout()
        row.setSpacing(5)
        top = QHBoxLayout()
        top.setSpacing(8)
        lab = QLabel(title)
        lab.setStyleSheet("font-size: 12.5px; font-weight: 600;")
        lab.setToolTip(tip)
        self._body_labels.append(lab)
        val = QLabel(fmt(getattr(self.win.prefs, "get", lambda k, d=None: d)(key, 0)))
        val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        sl = QSlider(Qt.Horizontal)
        sl.setRange(mn, mx)
        sl.setValue(int(self.win.prefs.get(key, mn)))
        sl.setFixedHeight(20)
        sl.setCursor(Qt.PointingHandCursor)
        sl.setToolTip(tip)
        sl.valueChanged.connect(lambda v, k=key, vl=val, f=fmt: self._on_slider(k, int(v), vl, f))
        top.addWidget(lab)
        top.addStretch(1)
        top.addWidget(val)
        row.addLayout(top)
        row.addWidget(sl)
        lay.addLayout(row)
        self.sliders[key] = sl
        self.value_labels[key] = val
        self.formats[key] = fmt

    def _on_slider(self, key: str, value: int, val_label: QLabel, fmt) -> None:
        val_label.setText(fmt(value))
        self.win.set_pref(key, value)

    def refresh_theme(self) -> None:
        c = P()
        dark = THEME["mode"] == "dark"
        # 设置面板浮在页面内容之上，需要足够致密的磨砂底，避免下方文字透上来
        self.tint = QColor(31, 33, 39, 248) if dark else QColor(250, 250, 252, 250)
        for lab in self._body_labels:
            lab.setStyleSheet(f"font-size: 12.5px; font-weight: 600; color: {c['qss_text']}; background: transparent;")
            if lab.toolTip():
                # 保留 tooltip 样式不需要改
                pass
        for key, lab in self.value_labels.items():
            lab.setStyleSheet(f"font-size: 11.5px; font-weight: 700; color: {c['accent']}; background: transparent;")
        self.dark_btn.setChecked(THEME["mode"] == "dark")
        self.light_btn.setChecked(THEME["mode"] == "light")
        self.anim_switch.set_checked_quiet(bool(self.win.prefs.get("animations", True)))
        for line in self.findChildren(QFrame, "setDivider"):
            line.setStyleSheet(f"QFrame#setDivider {{ background: {c['panel_border'].name(QColor.HexArgb)}; border: 0; }}")
        for key, sl in self.sliders.items():
            if key in self.formats and key in self.value_labels:
                self.value_labels[key].setText(self.formats[key](sl.value()))
        self.update()

    def _reset(self) -> None:
        self.win.reset_prefs()


class ResizeHandle(QWidget):
    """窗口八向拖拽缩放手柄：拖边/拖角即可在 1280 主界面与 244 缩小态之间切换。"""

    CURSORS = {
        "n": Qt.SizeVerCursor, "s": Qt.SizeVerCursor,
        "w": Qt.SizeHorCursor, "e": Qt.SizeHorCursor,
        "nw": Qt.SizeFDiagCursor, "se": Qt.SizeFDiagCursor,
        "ne": Qt.SizeBDiagCursor, "sw": Qt.SizeBDiagCursor,
    }

    def __init__(self, win: "MainWindow", direction: str):
        super().__init__(win)
        self.win = win
        self.direction = direction
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(self.CURSORS.get(direction, Qt.ArrowCursor))
        self.setToolTip("拖动边缘缩放；缩到比 780×520 小会自动变成缩小版并贴合 Wallpaper Engine" if direction == "se" else "")

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.win.begin_resize_drag(self.direction, event.globalPosition().toPoint())
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.LeftButton:
            self.win.resize_drag_move(event.globalPosition().toPoint())
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.win.end_resize_drag()
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:
        # 视觉上保持干净，不画角标；缩放手柄仍可拖动
        return


class OnboardingPage(QWidget):
    """首次打开的一键套用引导页：大号玻璃卡 + 唯一主按钮，按已安装壁纸自动排期。"""

    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.data: dict = {}
        self.hero_lay: QBoxLayout | None = None
        self.lower_lay: QBoxLayout | None = None
        self.right_wrap: QWidget | None = None
        self._narrow_hero: bool | None = None
        self._narrow_lower: bool | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.host = QWidget()
        self.host.setAttribute(Qt.WA_TranslucentBackground, True)
        self.scroll.setWidget(self.host)
        style_transparent_scroll(self.scroll, self.host)
        root.addWidget(self.scroll, 1)

        outer = QVBoxLayout(self.host)
        outer.setContentsMargins(36, TOPBAR_H + 10, 36, 14)
        outer.setSpacing(0)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        self.center = QWidget()
        self.center.setAttribute(Qt.WA_TranslucentBackground, True)
        self.center.setFixedWidth(1060)
        self.col = QVBoxLayout(self.center)
        self.col.setContentsMargins(0, 0, 0, 0)
        self.col.setSpacing(12)
        row.addStretch(1)
        row.addWidget(self.center, 0)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)
        self.refresh_content()

    @staticmethod
    def _clear_layout(layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
            elif item.layout() is not None:
                OnboardingPage._clear_layout(item.layout())

    def refresh_content(self) -> None:
        try:
            data = self.win.analyze_preset()
        except Exception:
            data = {
                "total_installed": 0, "matched": [], "skipped": [], "event_count": 0, "has_match": False,
            }
        self.data = data
        self._clear_layout(self.col)
        self.hero_lay = None
        self.lower_lay = None
        self.right_wrap = None
        self._narrow_hero = None
        self._narrow_lower = None
        c = P()
        text_c = c["qss_text"]
        muted_c = c["qss_muted"]
        accent_c = c["accent"]

        matched = list(data.get("matched") or [])
        total = int(data.get("total_installed") or 0)
        event_count = int(data.get("event_count") or 0)
        has_match = bool(data.get("has_match"))

        hero = GlassFrame(30)
        hero_lay = QBoxLayout(QBoxLayout.LeftToRight)
        hero_lay.setContentsMargins(36, 26, 26, 26)
        hero_lay.setSpacing(26)
        hero.setLayout(hero_lay)
        self.hero_lay = hero_lay

        left = QVBoxLayout()
        left.setSpacing(10)
        kicker = QLabel("FIRST RUN · 一键开始")
        kicker.setProperty("role", "kicker")
        title = QLabel("把壁纸库，排成一整年的期待")
        title.setObjectName("onboardTitle")
        title.setWordWrap(True)
        if total > 0:
            sub_text = (
                f"已读取你电脑上的 {total} 张 Wallpaper Engine 壁纸，能匹配上的主题直接排进未来一年："
                "圣诞换圣诞、夏天换夏天；没有对应壁纸的类目和二十四节气会安静跳过，不硬凑。"
            )
        else:
            sub_text = (
                "还没有检测到已安装的 Wallpaper Engine 壁纸。可以先逛逛壁纸库，订阅几张喜欢的，"
                "再回来一键排期；没有壁纸的类目会自动跳过，不硬凑。"
            )
        sub = QLabel(sub_text)
        sub.setObjectName("onboardSub")
        sub.setWordWrap(True)
        sub.setMaximumWidth(540)
        left.addWidget(kicker)
        left.addWidget(title)
        left.addWidget(sub)
        left.addSpacing(4)
        left.addStretch(1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self.apply_btn = QPushButton("一键套用我的壁纸排期" if has_match else "先逛逛壁纸库")
        self.apply_btn.setObjectName("onboardApplyBtn")
        self.apply_btn.setFixedHeight(48)
        self.apply_btn.setMinimumWidth(286)
        self.apply_btn.setCursor(Qt.PointingHandCursor)
        self.apply_btn.setToolTip("按已安装壁纸一次性排好节日与季节；今天若有匹配会顺手换上")
        self.apply_btn.clicked.connect(self.win.apply_onboarding_preset)
        btn_row.addWidget(self.apply_btn)
        if has_match:
            self.skip_btn = QPushButton("先逛逛，不套用")
            self.skip_btn.setObjectName("onboardSkipBtn")
            self.skip_btn.setFixedHeight(42)
            self.skip_btn.setCursor(Qt.PointingHandCursor)
            self.skip_btn.clicked.connect(self.win.skip_onboarding)
            btn_row.addWidget(self.skip_btn)
        btn_row.addStretch(1)
        left.addLayout(btn_row)
        note = QLabel("之后可在右上角齿轮里随时重新套用 · 只改排期，不修改 Wallpaper Engine 的配置与壁纸文件")
        note.setProperty("role", "faint")
        note.setStyleSheet("font-size: 10.5px; font-weight: 600;")
        note.setWordWrap(True)
        left.addWidget(note)
        hero_lay.addLayout(left, 1)

        right_wrap = QWidget()
        right_wrap.setAttribute(Qt.WA_TranslucentBackground, True)
        right_wrap.setFixedWidth(338)
        self.right_wrap = right_wrap
        rl = QVBoxLayout(right_wrap)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)

        preview = GlassFrame(22)
        pl = QVBoxLayout(preview)
        pl.setContentsMargins(16, 11, 16, 10)
        pl.setSpacing(4)
        phead = QHBoxLayout()
        phead.setSpacing(8)
        ptitle = QLabel("你的预设预览")
        ptitle.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {text_c};")
        ptag = QLabel("只排匹配上的主题")
        ptag.setStyleSheet(f"font-size: 10.5px; font-weight: 600; color: {muted_c};")
        phead.addWidget(ptitle)
        phead.addStretch(1)
        phead.addWidget(ptag)
        pl.addLayout(phead)
        if matched:
            for m in matched[:6]:
                row_l = QHBoxLayout()
                row_l.setSpacing(8)
                dot = QLabel()
                dot.setFixedSize(8, 8)
                dot.setStyleSheet(f"background: {accent_of(m['cat']).name()}; border-radius: 4px;")
                name = QLabel(str(m["title"]).replace("系列", ""))
                name.setStyleSheet(f"font-size: 11.5px; font-weight: 700; color: {text_c};")
                sample = str(m.get("sample") or "已安装壁纸")
                if len(sample) > 10:
                    sample = sample[:9] + "…"
                info = QLabel(f"{m['count']} 张 · {sample}")
                info.setStyleSheet(f"font-size: 10px; font-weight: 600; color: {muted_c};")
                row_l.addWidget(dot)
                row_l.addWidget(name)
                row_l.addStretch(1)
                row_l.addWidget(info)
                pl.addLayout(row_l)
            if len(matched) > 6:
                more = QLabel(f"还有 {len(matched) - 6} 个主题也会一起排进去")
                more.setStyleSheet(f"font-size: 10px; font-weight: 600; color: {muted_c};")
                pl.addWidget(more)
        else:
            empty = QLabel("暂时没有匹配到已安装的壁纸")
            empty.setStyleSheet(f"font-size: 11.5px; font-weight: 600; color: {muted_c};")
            pl.addWidget(empty)
        pl.addSpacing(2)
        pfoot = QLabel("圣诞换圣诞 · 夏天换夏天 · 缺的自动跳过")
        pfoot.setStyleSheet(f"font-size: 10px; font-weight: 600; color: {muted_c};")
        pl.addWidget(pfoot)

        rl.addWidget(preview)
        hero_lay.addWidget(right_wrap, 0)
        self.col.addWidget(hero)

        stats = QHBoxLayout()
        stats.setSpacing(12)
        for label, value in (
            ("已识别已安装壁纸", f"{total} 张"),
            ("这次排好的主题", f"{len(matched)} 类"),
            ("未来一年换壁纸节点", f"{event_count} 次"),
        ):
            card = StatCard(label)
            card.value.setStyleSheet(f"font-size: 22px; font-weight: 800; color: {text_c}; background: transparent;")
            card.set_value(value)
            card.setMinimumHeight(58)
            stats.addWidget(card, 1)
        self.col.addLayout(stats)

        lower = QBoxLayout(QBoxLayout.LeftToRight)
        lower.setSpacing(14)
        self.lower_lay = lower
        left_card = GlassFrame(22)
        ll = QVBoxLayout(left_card)
        ll.setContentsMargins(16, 11, 16, 11)
        ll.setSpacing(3)
        t1 = QLabel("这次会用到你的这些壁纸")
        t1.setStyleSheet(f"font-size: 12.5px; font-weight: 700; color: {text_c};")
        s1 = QLabel("每类从你已安装的壁纸里按日期轮流用；只改排期，不搬运、不删除你的文件。")
        s1.setWordWrap(True)
        s1.setStyleSheet(f"font-size: 10.5px; font-weight: 600; color: {muted_c};")
        ll.addWidget(t1)
        ll.addWidget(s1)
        if matched:
            for m in matched[:7]:
                row_l = QHBoxLayout()
                row_l.setSpacing(8)
                dot = QLabel()
                dot.setFixedSize(7, 7)
                dot.setStyleSheet(f"background: {accent_of(m['cat']).name()}; border-radius: 3px;")
                n = QLabel(str(m["title"]))
                n.setStyleSheet(f"font-size: 12px; font-weight: 700; color: {text_c};")
                rules = list(m.get("rules") or [])
                rt = "、".join(rules[:4]) + (" 等" if len(rules) > 4 else "")
                if rt:
                    rlab = QLabel(rt)
                    rlab.setStyleSheet(f"font-size: 10.5px; font-weight: 600; color: {muted_c};")
                    row_l.addWidget(dot)
                    row_l.addWidget(n)
                    row_l.addWidget(rlab)
                else:
                    row_l.addWidget(dot)
                    row_l.addWidget(n)
                row_l.addStretch(1)
                cnt = QLabel(f"{m['count']} 张")
                cnt.setStyleSheet(f"font-size: 11px; font-weight: 700; color: {accent_c};")
                row_l.addWidget(cnt)
                ll.addLayout(row_l)
        else:
            none = QLabel("暂时没有可以自动排入的主题。")
            none.setStyleSheet(f"font-size: 11.5px; font-weight: 600; color: {muted_c};")
            ll.addWidget(none)
        lower.addWidget(left_card, 3)

        right_card = GlassFrame(22)
        rcl = QVBoxLayout(right_card)
        rcl.setContentsMargins(16, 11, 16, 11)
        rcl.setSpacing(4)
        t2 = QLabel("这些先跳过")
        t2.setStyleSheet(f"font-size: 12.5px; font-weight: 700; color: {text_c};")
        s2 = QLabel("没有对应壁纸的节日不硬凑；二十四节气默认不做，不用凑满整套。")
        s2.setWordWrap(True)
        s2.setStyleSheet(f"font-size: 10.5px; font-weight: 600; color: {muted_c};")
        rcl.addWidget(t2)
        rcl.addWidget(s2)
        skipped = data.get("skipped") or []
        if skipped:
            skip_names = "、".join(str(s["title"]).replace("系列", "") for s in skipped)
        else:
            skip_names = "无"
        sk = QLabel(f"当前缺少壁纸：{skip_names}　·　二十四节气（默认不做）")
        sk.setWordWrap(True)
        sk.setStyleSheet(f"font-size: 10.5px; font-weight: 600; color: {muted_c};")
        rcl.addWidget(sk)
        rcl.addStretch(1)
        go_btn = QPushButton("去壁纸库看看推荐")
        go_btn.setObjectName("ghostBtn")
        go_btn.setFixedHeight(32)
        go_btn.setCursor(Qt.PointingHandCursor)
        go_btn.clicked.connect(self.win.skip_onboarding)
        rcl.addWidget(go_btn, 0, Qt.AlignLeft)
        lower.addWidget(right_card, 2)
        self.col.addLayout(lower)
        self._apply_responsive()

    def _apply_responsive(self) -> None:
        w = self.width()
        if hasattr(self, "center") and self.center is not None:
            self.center.setFixedWidth(max(340, min(1060, w - 92)))
        narrow_hero = w < 1080
        if self.hero_lay is not None and narrow_hero != self._narrow_hero:
            self._narrow_hero = narrow_hero
            self.hero_lay.setDirection(QBoxLayout.TopToBottom if narrow_hero else QBoxLayout.LeftToRight)
            self.hero_lay.setSpacing(16 if narrow_hero else 22)
            if self.right_wrap is not None:
                if narrow_hero:
                    self.right_wrap.setMinimumWidth(0)
                    self.right_wrap.setMaximumWidth(16777215)
                else:
                    self.right_wrap.setFixedWidth(338)
        narrow_lower = w < 920
        if self.lower_lay is not None and narrow_lower != self._narrow_lower:
            self._narrow_lower = narrow_lower
            self.lower_lay.setDirection(QBoxLayout.TopToBottom if narrow_lower else QBoxLayout.LeftToRight)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_responsive()


class MainWindow(QWidget):
    def __init__(self, base_dir: Path, screenshot_arg: str | None = None, mini_arg: bool = False):
        super().__init__()
        self.base_dir = base_dir
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint | Qt.WindowMinMaxButtonsHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(app_icon())
        self.setAcceptDrops(True)
        self.setMouseTracking(True)

        # data
        self.config = load_config(base_dir / "rules.json")
        self.packs = load_packs(base_dir / "packs")
        self.state_path = data_dir() / "state.json"
        self.uploads_meta_path = data_dir() / "uploads.json"
        saved_state = self._load_json(self.state_path) or {}
        if saved_state.get("theme") in ("dark", "light"):
            THEME["mode"] = saved_state["theme"]
        saved_prefs = saved_state.get("prefs") if isinstance(saved_state.get("prefs"), dict) else {}
        self.prefs = {
            "transparency": max(0, min(55, int(saved_prefs.get("transparency", 18)))),
            "glow": max(0, min(100, int(saved_prefs.get("glow", 85)))),
            "blur": max(0, min(100, int(saved_prefs.get("blur", 60)))),
            "animations": bool(saved_prefs.get("animations", True)),
            "refraction": max(0, min(100, int(saved_prefs.get("refraction", 100)))),
        }
        APPEARANCE["transparency"] = self.prefs["transparency"]
        APPEARANCE["glow"] = self.prefs["glow"]
        APPEARANCE["blur"] = self.prefs["blur"]
        APPEARANCE["animations"] = self.prefs["animations"]
        APPEARANCE["refraction"] = self.prefs["refraction"]
        self.overrides: dict[str, str] = {
            k: v for k, v in (saved_state.get("overrides") or {}).items() if isinstance(k, str) and v in VALID_CATS
        }
        self.orders: dict[str, list[str]] = {}
        for cid, arr in (saved_state.get("orders") or {}).items():
            if cid in VALID_CATS and isinstance(arr, list):
                self.orders[cid] = [x for x in arr if isinstance(x, str)]
        self.onboarded = bool(saved_state.get("onboarded", False))
        self.preset_meta: dict = dict(saved_state.get("preset")) if isinstance(saved_state.get("preset"), dict) else {}
        self._mini_arg = bool(mini_arg)
        self.cards: list[CardItem] = []
        self._year_plans_cache: dict[int, list[DayPlan]] = {}
        self._by_id: dict[str, CardItem] = {}
        self._plan_match_cache: dict = {}
        self._cards_version = 0
        self._we_by_id: dict[str, object] = {}
        self.we_info = None
        self._online_thread: threading.Thread | None = None
        self._online_worker_done = False
        self._online_worker_result: list[dict] = []
        self._online_poll_timer: QTimer | None = None
        self._online_notify = False
        self._apply_preset_flags()
        self._build_cards()
        self.is_mini = False
        self.game_mode = False
        self.mini_attached = False
        self.detached_by_user = False
        self.we_running = False
        self.we_was_running = False
        self._we_inited = False
        self._auto_shrunk_for_we = False
        self._anim: QPropertyAnimation | None = None
        self._anim_easing: QEasingCurve | None = None
        self._morph_from: QPixmap | None = None
        self._morph_to: QPixmap | None = None
        self._morph_from_size = QSize()
        self._morph_to_size = QSize()
        self._morph_t = 0.0
        self._morph_lin = 0.0
        self._morph_expanding = False
        self._normal_geo: QRect | None = None
        self._last_today = None
        self._toggle_times: list[float] = []
        self._egg_shown_at = 0.0
        # 液态玻璃 / 缩放拖拽 / 跟随状态
        self._glass_pending = False
        # 整窗背景缓存：渐变+环境光只渲染一次，玻璃折射直接采样它，重绘不再重复画渐变
        self._bg_cache_key = None
        self._bg_cache_img: QImage | None = None
        self._ghost_active = False
        self._ghost_compact = False
        self._resize_dir: str | None = None
        self._resize_start_pt = QPoint()
        self._resize_start_geo = QRect()
        self._resize_origin_geo = QRect()
        self._resize_moved = False
        self._resize_was_mini = False
        self._skip_resize_ghost = False
        self._we_hwnd: int | None = None
        self._mini_dragging = False
        self._mini_moved = False
        self._ext_wins: dict[str, QRect] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.body = QWidget(self)
        self.body.setAttribute(Qt.WA_TranslucentBackground, True)
        body_lay = QVBoxLayout(self.body)
        body_lay.setContentsMargins(0, 0, 0, 0)
        body_lay.setSpacing(0)
        self.stack = SlideStack(self.body)
        self.library = LibraryPage(self)
        self.schedule = SchedulePage(self)
        self.year_page = YearPage(self)
        self.onboarding = OnboardingPage(self)
        self.stack.add_page(self.library)
        self.stack.add_page(self.schedule)
        self.stack.add_page(self.year_page)
        self.stack.add_page(self.onboarding)
        body_lay.addWidget(self.stack)
        self.mini = MiniView(self)
        self.mini.hide()
        body_lay.addWidget(self.mini)
        root.addWidget(self.body, 1)
        self.stack.on_frame = self.notify_glass

        # 顶栏悬浮在最上层：页面内容从它下面滚过，被毛玻璃模糊透射
        self.topbar = TopBar(self)
        self.topbar.setGeometry(0, 0, MAIN_W, TOPBAR_H)
        self.topbar.raise_()

        self.grip = QSizeGrip(self)
        self.grip.setFixedSize(18, 18)
        self.grip.hide()
        self._handles: dict[str, ResizeHandle] = {}
        self._build_resize_handles()
        self.toast_frame = GlassFrame(20, parent=self)
        self.toast_frame.setAttribute(Qt.WA_TranslucentBackground, True)
        self.toast_frame.setVisible(False)
        tl = QHBoxLayout(self.toast_frame)
        tl.setContentsMargins(16, 0, 14, 0)
        tl.setSpacing(10)
        tl.setAlignment(Qt.AlignVCenter)
        self.toast_icon = ToastIcon(self.toast_frame)
        tl.addWidget(self.toast_icon, 0, Qt.AlignVCenter)
        self.toast_label = QLabel("")
        self.toast_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.toast_label.setStyleSheet(f"color: {P()['qss_toast_fg']}; font-size: 13px; font-weight: 600; background: transparent;")
        tl.addWidget(self.toast_label, 0, Qt.AlignVCenter)
        self.toast_action = QPushButton("")
        self.toast_action.setObjectName("primaryBtn")
        self.toast_action.setFixedHeight(26)
        self.toast_action.setCursor(Qt.PointingHandCursor)
        self.toast_action.hide()
        self.toast_action.clicked.connect(self._toast_action_clicked)
        tl.addWidget(self.toast_action, 0, Qt.AlignVCenter)
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self._hide_toast)
        self._toast_cb = None
        self._toast_text = ""
        self._toast_action_label: str | None = None
        self._toast_effect = QGraphicsOpacityEffect(self.toast_frame)
        self._toast_effect.setOpacity(1.0)
        self.toast_frame.setGraphicsEffect(self._toast_effect)
        self._toast_pos_anim: QPropertyAnimation | None = None
        self._toast_op_anim: QPropertyAnimation | None = None

        self.settings_panel = SettingsPanel(self)
        self.settings_panel.hide()
        self._settings_open = False
        self._settings_anim = None
        self._settings_effect = QGraphicsOpacityEffect(self.settings_panel)
        self._settings_effect.setOpacity(1.0)
        self.settings_panel.setGraphicsEffect(self._settings_effect)
        self._pref_timer = QTimer(self)
        self._pref_timer.setSingleShot(True)
        self._pref_timer.setInterval(55)
        self._pref_timer.timeout.connect(self._apply_pref_changes)

        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.setToolTip(APP_NAME)
        self._build_tray()
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()

        # timers
        self.clock_timer = QTimer(self)
        self.clock_timer.setInterval(1000)
        self.clock_timer.timeout.connect(self._tick_clock)
        self.clock_timer.start()
        self.we_timer = QTimer(self)
        self.we_timer.setInterval(900)
        self.we_timer.timeout.connect(self._tick_we)
        self.we_timer.start()
        # 16ms 轻量跟随：只对缓存的 WE 窗口句柄做一次 GetWindowRect，拖动 WE 时缩小版能实时贴住
        self.follow_timer = QTimer(self)
        self.follow_timer.setInterval(16)
        self.follow_timer.timeout.connect(self._follow_tick)
        self.follow_timer.start()

        self.resize(MAIN_W, MAIN_H)
        self.setMinimumSize(MAIN_MIN_W, MAIN_MIN_H)
        self._center_on_screen()
        self.apply_theme()
        self.library.rebuild()
        self.refresh_today()
        self._tick_we()
        self.onboarding.refresh_content()
        if not self.onboarded and not mini_arg:
            self.topbar.set_onboarding(True)
            self.stack.set_index(3, animate=False)
        QTimer.singleShot(0, self.notify_glass)
        QTimer.singleShot(80, self.notify_glass)
        QTimer.singleShot(600, self._warm_video_thumbs)
        if not mini_arg:
            QTimer.singleShot(1400, self._prebuild_pages)
            QTimer.singleShot(2600, self._auto_refresh_winter_online)

        if mini_arg:
            QTimer.singleShot(500, self.shrink_to_mini)
        if screenshot_arg:
            QTimer.singleShot(900, lambda: self._grab_to(screenshot_arg))

    # ---------- 一键预设 / 首次引导 ----------
    def _apply_preset_flags(self) -> None:
        meta = getattr(self, "preset_meta", None) or {}
        if not meta or ("disabled_rules" not in meta and not meta.get("applied_at")):
            return
        disabled = set(str(x) for x in (meta.get("disabled_rules") or []))
        for r in self.config.rules:
            r.enabled = r.name not in disabled
        try:
            n = int(meta.get("changes_per_year", 12))
        except Exception:
            n = 12
        self.config.yearly_plan.enabled = True
        self.config.yearly_plan.changes_per_year = max(4, min(24, n))

    def _installed_pool_by_cat(self) -> tuple[dict[str, list[CardItem]], int]:
        """返回按当前归类分好的已安装 WE 壁纸池，以及所有已安装 WE 壁纸总数。"""
        pool: dict[str, list[CardItem]] = {}
        total = 0
        for c in self.cards:
            if c.online or c.we_entry is None:
                continue
            try:
                if not Path(c.we_entry).exists():
                    continue
            except Exception:
                continue
            total += 1
            cat = self.bucket_of(c)
            if cat in VALID_CATS and cat != UNCATEGORIZED_ID:
                pool.setdefault(cat, []).append(c)
        for lst in pool.values():
            lst.sort(key=lambda x: (x.title or "").lower())
        return pool, total

    def _compute_preset_meta(self) -> dict:
        by_cat, total_installed = self._installed_pool_by_cat()
        enabled: list[str] = []
        disabled: list[str] = []
        for r in self.config.rules:
            pack = r.pack or self.config.fallback_pack
            ok = (
                r.enabled
                and r.kind not in ("solar_term", "anniversary")
                and pack in by_cat
                and pack != UNCATEGORIZED_ID
            )
            if ok:
                enabled.append(r.name)
            else:
                disabled.append(r.name)
        # 注意：r.enabled 可能已被上一次预设改过；这里希望「重新套用」能重新纳入新补的类目，
        # 因此只要 kind/pack 允许，就按配置恢复启用：把因旧预设被禁用的规则也重新算进来。
        if self.preset_meta:
            disabled = []
            enabled = []
            for r in self.config.rules:
                pack = r.pack or self.config.fallback_pack
                if r.kind in ("solar_term", "anniversary") or pack not in by_cat or pack == UNCATEGORIZED_ID:
                    disabled.append(r.name)
                else:
                    enabled.append(r.name)
        enabled_set = set(enabled)
        main_order = ("christmas", "winter", "spring", "summer", "autumn", "festival-cn", "festival")
        matched: list[dict] = []
        for cid in main_order:
            if cid not in by_cat:
                continue
            rules = [
                r.name for r in self.config.rules
                if (r.pack or self.config.fallback_pack) == cid and r.name in enabled_set
            ]
            if not rules:
                continue
            cards = by_cat[cid]
            matched.append({
                "cat": cid,
                "title": CAT_BY_ID.get(cid, {}).get("title", cid),
                "count": len(cards),
                "rules": rules,
                "sample": cards[0].title,
            })
        skipped = [
            {"cat": cid, "title": CAT_BY_ID.get(cid, {}).get("title", cid)}
            for cid in main_order if cid not in by_cat
        ]
        meta = {
            "disabled_rules": disabled,
            "enabled_rules": enabled,
            "changes_per_year": 12,
            "applied_at": datetime.now().isoformat(timespec="seconds"),
            "matched_cats": [m["cat"] for m in matched],
        }
        return {
            "matched": matched,
            "skipped": skipped,
            "enabled_rules": enabled,
            "disabled_rules": disabled,
            "meta": meta,
            "total_installed": total_installed,
            "categorized_installed": sum(len(v) for v in by_cat.values()),
            "has_match": bool(matched),
        }

    def _count_preset_nodes(self, enabled_names: set[str]) -> int:
        """按预设规则模拟未来 365 天，数一数会换几次壁纸（相邻同主题只算一个节点）。"""
        old_flags = [(r, r.enabled) for r in self.config.rules]
        old_cp = self.config.yearly_plan.changes_per_year
        old_en = self.config.yearly_plan.enabled
        for r in self.config.rules:
            r.enabled = r.name in enabled_names
        self.config.yearly_plan.enabled = True
        self.config.yearly_plan.changes_per_year = 12
        self._year_plans_cache.clear()
        self._plan_match_cache.clear()
        today = date.today()
        year = today.year + (1 if today.month == 12 else 0)
        count = 0
        prev_sig: tuple | None = None
        try:
            d = date(year, 1, 1)
            while d.year == year:
                plan = resolve_day(self.config, self.packs, d)
                sig = (plan.pack, plan.wallpaper_path or plan.wallpaper)
                if sig != prev_sig:
                    if self.pick_wallpaper_for_plan(plan) is not None:
                        count += 1
                prev_sig = sig
                d = date.fromordinal(d.toordinal() + 1)
        finally:
            for r, flag in old_flags:
                r.enabled = flag
            self.config.yearly_plan.changes_per_year = old_cp
            self.config.yearly_plan.enabled = old_en
            self._year_plans_cache.clear()
            self._plan_match_cache.clear()
        return count

    def analyze_preset(self) -> dict:
        data = self._compute_preset_meta()
        data["event_count"] = (
            self._count_preset_nodes(set(data["enabled_rules"])) if data["has_match"] else 0
        )
        # 规则开关在多线程/多循环里被临时改过，回到当前已保存的预设状态
        self._apply_preset_flags()
        self._year_plans_cache.clear()
        self._plan_match_cache.clear()
        return data

    def _reload_plan_views(self) -> None:
        self._year_plans_cache.clear()
        self._plan_match_cache.clear()
        self.schedule._built = False
        self.year_page._built = False
        if self.schedule.isVisible():
            self.schedule.rebuild()
            self.schedule._built = True
        if self.year_page.isVisible():
            self.year_page.rebuild()
            self.year_page._built = True
        self.refresh_today()

    def _today_match_card(self) -> CardItem | None:
        try:
            plan = resolve_day(self.config, self.packs, date.today())
            return self.pick_wallpaper_for_plan(plan)
        except Exception:
            return None

    def _apply_today_after_preset(self, card_id: str, nodes: int) -> None:
        item = self.item_by_id(card_id)
        if item is None:
            self.show_toast(f"已套用推荐预设：未来一年排好 {nodes} 个换壁纸节点", 4800)
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            ok, msg = self.apply_card_to_wallpaper(item)
        finally:
            QApplication.restoreOverrideCursor()
        short = item.title if len(item.title) <= 14 else item.title[:13] + "…"
        if ok:
            self.show_toast(f"预设已生效 · 今天已换上「{short}」· 全年 {nodes} 个换壁纸节点", 5600)
        else:
            self.show_toast(f"预设已生效（全年 {nodes} 个节点）；今天这张没换成，已保留原壁纸：{msg}", 6200)

    def apply_onboarding_preset(self) -> None:
        """首次引导主按钮 / 重新套用：按已安装壁纸排好未来一年。
        今天没有匹配的节日壁纸时保留用户当前桌面壁纸，绝不把桌面搞黑。"""
        data = self.analyze_preset()
        self.onboarding.data = data
        if not data["has_match"]:
            self.skip_onboarding()
            self.show_toast("没有可匹配的节日壁纸，已保留你当前的桌面壁纸；想换一张点「随机壁纸」", 5000)
            return
        self.preset_meta = data["meta"]
        self.onboarded = True
        self._apply_preset_flags()
        self._reload_plan_views()
        self.topbar.set_onboarding(False)
        self.save_state()
        self.library.refresh_apply_bar()
        self.switch_page(1)
        nodes = int(data["event_count"])
        today_card = self._today_match_card()
        if today_card is not None:
            QTimer.singleShot(360, lambda cid=today_card.id, n=nodes: self._apply_today_after_preset(cid, n))
        else:
            self.show_toast(f"已排好未来一年 {nodes} 个换壁纸节点；今天没有匹配壁纸，保留你当前的壁纸，想换点「随机壁纸」", 5200)

    def skip_onboarding(self) -> None:
        was_onboarding = not self.onboarded
        self.onboarded = True
        self.topbar.set_onboarding(False)
        self.save_state()
        self.library.refresh_apply_bar()
        if self.stack.index == 3 or was_onboarding:
            self.switch_page(0)
            self.show_toast("已进入壁纸库；点上方「一键套用」即可排好全年壁纸", 4800)

    def reapply_preset_from_settings(self) -> None:
        self.hide_settings_panel(animate=False)
        data = self.analyze_preset()
        self.onboarding.data = data
        if not data["has_match"]:
            self.show_toast("没有可匹配的节日壁纸；你当前的桌面壁纸不受影响，想换一张点「随机壁纸」", 5000)
            return
        self.preset_meta = data["meta"]
        self.onboarded = True
        self._apply_preset_flags()
        self._reload_plan_views()
        self.topbar.set_onboarding(False)
        self.save_state()
        self.library.refresh_apply_bar()
        self.switch_page(1)
        self.show_toast(f"已重新套用推荐预设：未来一年 {data['event_count']} 个换壁纸节点", 4800)

    # ---------- data ----------
    def _load_json(self, path: Path):
        try:
            if path.is_file():
                return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None
        return None

    def save_state(self) -> None:
        try:
            data = {
                "theme": THEME["mode"],
                "overrides": self.overrides,
                "orders": self.orders,
                "prefs": self.prefs,
                "onboarded": bool(getattr(self, "onboarded", False)),
                "preset": getattr(self, "preset_meta", {}) or {},
            }
            self.state_path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    def _save_uploads_meta(self) -> None:
        meta = [
            {
                "id": c.id,
                "title": c.title,
                "type": c.type,
                "file": str(Path(c.file).name) if c.file else "",
                "size": c.size,
                "initial": c.initial,
            }
            for c in self.cards
            if c.upload and c.file
        ]
        try:
            self.uploads_meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _build_cards(self) -> None:
        self.cards = []
        self._cards_version = getattr(self, "_cards_version", 0) + 1
        self._we_by_id: dict[str, object] = {}
        self.we_info = None
        self.we_running = False
        self._plan_match_cache: dict = {}
        # 真实壁纸库：只收 Wallpaper Engine 已安装项目（工坊 + 本地 WE 项目）+ 真实冬日工坊推荐 + 用户上传
        # 不再把内置壁纸包封面当作壁纸卡片，避免「冬日系列 01/02」这类假壁纸出现或被设到桌面
        try:
            info = we.detect_wallpaper_engine(scan=True)
            self.we_info = info
            self.we_running = bool(info.running)
            for proj in info.projects:
                preview = Path(proj.preview) if proj.preview else None
                if preview and not preview.is_file():
                    preview = None
                title = (proj.title or Path(proj.directory).name or "未命名壁纸").strip()
                cat = classify_text(title, list(proj.tags or ())) or UNCATEGORIZED_ID
                wid = str(proj.id or "")
                entry = Path(proj.entry)
                self._we_by_id[wid] = proj
                self.cards.append(
                    CardItem(
                        id=f"we:{proj.id}",
                        title=title,
                        type=proj.type or "scene",
                        tags=list(proj.tags or ()),
                        initial=cat,
                        file=preview,
                        source="workshop",
                        size=0,
                        we_entry=entry,
                        workshop_id=wid,
                    )
                )
        except Exception:
            pass
        # 真实冬日工坊推荐：随包已核实的工坊作品 + 联网刷新缓存；已安装的以本地项目卡片为准
        try:
            installed_ids = {str(k) for k in self._we_by_id}
            for rec in wc.load_winter_catalog(self.base_dir, data_dir()):
                wid = str(rec.get("id") or "")
                if not wid or wid in installed_ids:
                    continue
                preview = rec.get("preview_path")
                preview_path = Path(preview) if preview else None
                if preview_path is not None and not preview_path.is_file():
                    preview_path = None
                self.cards.append(
                    CardItem(
                        id=f"weonline:{wid}",
                        title=str(rec.get("title") or f"工坊壁纸 {wid}"),
                        type=str(rec.get("type") or "scene"),
                        tags=list(rec.get("tags") or []),
                        initial="winter",
                        file=preview_path,
                        source="workshop_online",
                        size=int(rec.get("file_size") or 0),
                        we_entry=None,
                        workshop_id=wid,
                        online=True,
                        subscriptions=int(rec.get("subscriptions") or 0),
                    )
                )
        except Exception:
            pass
        # uploads
        up_meta = self._load_json(self.uploads_meta_path) or []
        for rec in up_meta:
            try:
                fpath = uploads_dir() / rec.get("file", "")
                if not fpath.is_file():
                    continue
                title = rec.get("title") or fpath.stem
                kind = rec.get("type") if rec.get("type") in ("image", "video") else ("video" if fpath.suffix.lower() in {".mp4", ".webm", ".mov", ".m4v", ".ogv", ".avi"} else "image")
                initial = classify_text(title, []) or UNCATEGORIZED_ID
                self.cards.append(
                    CardItem(
                        id=rec.get("id") or f"up:{uuid.uuid4().hex[:10]}",
                        title=title,
                        type=kind,
                        tags=[],
                        initial=initial,
                        file=fpath,
                        upload=True,
                        source="upload",
                        size=int(rec.get("size") or fpath.stat().st_size),
                    )
                )
            except Exception:
                continue
        self._by_id = {c.id: c for c in self.cards}
        self.we_was_running = self.we_running

    def item_by_id(self, item_id: str) -> CardItem | None:
        return self._by_id.get(item_id)

    def bucket_of(self, item: CardItem) -> str:
        cat = self.overrides.get(item.id, item.initial)
        return cat if cat in VALID_CATS else UNCATEGORIZED_ID

    def bucket_of_id(self, item_id: str) -> str:
        it = self._by_id.get(item_id)
        return self.bucket_of(it) if it else UNCATEGORIZED_ID

    def items_in(self, category_id: str) -> list[CardItem]:
        lst = [c for c in self.cards if self.bucket_of(c) == category_id]
        by_id = {c.id: c for c in lst}
        saved = self.orders.get(category_id, [])
        out: list[CardItem] = []
        for cid in saved:
            if cid in by_id:
                out.append(by_id.pop(cid))
        for c in lst:
            if c.id in by_id:
                out.append(by_id.pop(c.id))
        return out

    def all_lists(self) -> dict[str, list[str]]:
        return {cid: [c.id for c in self.items_in(cid)] for cid in VALID_CATS}

    def year_plans(self, year: int) -> list[DayPlan]:
        plans = self._year_plans_cache.get(year)
        if plans is None:
            plans = build_year_plan(self.config, self.packs, year)
            self._year_plans_cache[year] = plans
        return plans

    def today_lunar_text(self) -> str:
        plan = self._last_today
        if plan is not None:
            return plan.lunar_text or ""
        return ""

    def today_plan_text(self) -> str:
        plan = self._last_today
        if plan is None:
            return "—"
        match = self.pick_wallpaper_for_plan(plan)
        if match:
            return match.title
        pack = self.packs.get(plan.pack)
        return f"{pack.title if pack else plan.pack}（待安装 WE 壁纸）"

    def refresh_today(self) -> None:
        try:
            plan = resolve_day(self.config, self.packs, date.today())
            self._last_today = plan
            pack = self.packs.get(plan.pack)
            match = self.pick_wallpaper_for_plan(plan)
            if match:
                title = f"今日：{match.title}"
                msg = plan.message or (plan.label or "")
                thumb = Path(match.file) if match.file and Path(match.file).is_file() else None
            else:
                title = f"今日：{pack.title if pack else plan.pack}"
                msg = (plan.message or plan.label or "") + " · 还没装匹配的 WE 壁纸"
                thumb = None
            self.mini.set_today(title, msg, thumb)
        except Exception:
            self.mini.set_today("今日安排", "还没有为今天生成计划", None)
        self.mini.refresh_clock()
        if getattr(self.schedule, "_built", False):
            try:
                self.schedule.stat_today.set_value(self.today_plan_text())
            except Exception:
                pass

    # ---------- theme ----------
    def apply_theme(self) -> None:
        # 只刷新主窗口样式表（比 QApplication 级快很多），并原地更新子页配色，不重建控件
        self.setStyleSheet(app_qss())
        self.library.upload_btn.setIcon(make_glyph("upload", 17, P()["accent_text"]))
        self.library.random_btn.setIcon(make_glyph("shuffle", 16, P()["icon"]))
        self.topbar.refresh_theme()
        self.mini.refresh_theme()
        self._refresh_toast_style()
        if hasattr(self, "settings_panel"):
            self.settings_panel.refresh_theme()
        # 滚动条也是自绘主题色，切换深浅色时同步刷新
        for scroll, host in (
            (self.library.scroll, self.library.host),
            (self.schedule.scroll, self.schedule.host),
            (self.year_page.scroll, self.year_page.host),
        ):
            try:
                style_transparent_scroll(scroll, host)
            except Exception:
                pass
        for sec in self.library.sections.values():
            sec.update()
            sec.list.viewport().update()
        self.library.update()
        if self.schedule._built:
            self.schedule.refresh_theme()
        if self.year_page._built:
            self.year_page.host.update()
            self.year_page.scroll.viewport().update()
            self.year_page.update()
        menu = getattr(self, "_tray_menu", None)
        if menu is not None:
            menu.setStyleSheet(app_qss())
        for h in getattr(self, "_handles", {}).values():
            h.update()
        if hasattr(self, "onboarding"):
            try:
                self.onboarding.refresh_content()
            except Exception:
                pass
        self.update()
        self.notify_glass()
        QTimer.singleShot(30, self.notify_glass)

    def toggle_theme(self) -> None:
        self.set_theme_mode("light" if THEME["mode"] == "dark" else "dark")

    def set_theme_mode(self, mode: str) -> None:
        if mode not in ("dark", "light"):
            return
        THEME["mode"] = mode
        self.save_state()
        self.apply_theme()

    # ---------- 外观偏好 / 设置浮层 ----------
    def set_pref(self, key: str, value) -> None:
        if key not in self.prefs:
            return
        if key == "animations":
            val = bool(value)
        else:
            val = int(value)
            if key == "transparency":
                val = max(0, min(55, val))
            else:
                val = max(0, min(100, val))
        if self.prefs.get(key) == val:
            return
        self.prefs[key] = val
        if key in ("transparency", "glow", "blur", "refraction"):
            APPEARANCE[key] = val
        elif key == "animations":
            APPEARANCE["animations"] = val
        if hasattr(self, "_pref_timer"):
            self._pref_timer.start()

    def reset_prefs(self) -> None:
        defaults = {
            "transparency": 18, "glow": 85, "blur": 60, "animations": True, "refraction": 100,
        }
        self.prefs = dict(defaults)
        APPEARANCE["transparency"] = defaults["transparency"]
        APPEARANCE["glow"] = defaults["glow"]
        APPEARANCE["blur"] = defaults["blur"]
        APPEARANCE["animations"] = defaults["animations"]
        APPEARANCE["refraction"] = defaults["refraction"]
        if hasattr(self, "settings_panel"):
            for key, sl in self.settings_panel.sliders.items():
                sl.blockSignals(True)
                sl.setValue(int(self.prefs[key]))
                sl.blockSignals(False)
            self.settings_panel.refresh_theme()
        self.save_state()
        self._refresh_appearance()

    def _apply_pref_changes(self) -> None:
        self.save_state()
        self._refresh_appearance()

    def _refresh_appearance(self) -> None:
        """透明度 / 光晕 / 毛玻璃变化：只重绘自绘玻璃层，不重建控件、不重载壁纸库。"""
        self.topbar.refresh_theme()
        if hasattr(self, "settings_panel"):
            self.settings_panel.refresh_theme()
        self.library.host.update()
        self.library.update()
        for sec in self.library.sections.values():
            sec.update()
            sec.list.viewport().update()
        if getattr(self.schedule, "_built", False):
            self.schedule.refresh_theme()
        if getattr(self.year_page, "_built", False):
            self.year_page.host.update()
            self.year_page.scroll.viewport().update()
            self.year_page.update()
        self.mini.refresh_theme()
        if hasattr(self, "toast_frame"):
            self._refresh_toast_style()
        self.update()
        self.notify_glass()

    def toggle_settings_panel(self) -> None:
        if self.is_mini:
            return
        if self.settings_panel.isVisible():
            self.hide_settings_panel()
        else:
            self.show_settings_panel()

    def show_settings_panel(self) -> None:
        if self.is_mini:
            return
        self._position_settings_panel()
        self.settings_panel.refresh_theme()
        self.settings_panel.show()
        self.settings_panel.raise_()
        self.topbar.settings_btn.setChecked(True)
        self._settings_open = True
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)
        # 轻量滑入 + 淡入
        end_pos = self.settings_panel.pos()
        start_pos = QPoint(end_pos.x(), end_pos.y() - 8)
        if APPEARANCE.get("animations", True):
            self.settings_panel.move(start_pos)
            self._settings_effect.setOpacity(0.0)
            group = QParallelAnimationGroup(self)
            pa = QPropertyAnimation(self.settings_panel, b"pos", group)
            pa.setDuration(160)
            pa.setStartValue(start_pos)
            pa.setEndValue(end_pos)
            pa.setEasingCurve(QEasingCurve.OutCubic)
            oa = QPropertyAnimation(self._settings_effect, b"opacity", group)
            oa.setDuration(140)
            oa.setStartValue(0.0)
            oa.setEndValue(1.0)
            group.addAnimation(pa)
            group.addAnimation(oa)
            group.start()
            self._settings_anim = group
        else:
            self._settings_effect.setOpacity(1.0)

    def hide_settings_panel(self, animate: bool = True) -> None:
        if not hasattr(self, "settings_panel"):
            return
        self._settings_open = False
        try:
            self.topbar.settings_btn.setChecked(False)
        except Exception:
            pass
        app = QApplication.instance()
        if app is not None:
            try:
                app.removeEventFilter(self)
            except Exception:
                pass
        if getattr(self, "_settings_anim", None) is not None:
            try:
                self._settings_anim.stop()
            except Exception:
                pass
            self._settings_anim = None
        self._settings_effect.setOpacity(1.0)
        self.settings_panel.hide()

    def _position_settings_panel(self) -> None:
        if not hasattr(self, "settings_panel"):
            return
        self.settings_panel.adjustSize()
        w, h = self.settings_panel.width(), self.settings_panel.height()
        try:
            right = self.topbar.settings_btn.mapTo(self, QPoint(self.topbar.settings_btn.width(), 0)).x()
        except Exception:
            right = self.width() - 88
        x = max(12, min(self.width() - w - 12, right - w + 4))
        y = TOPBAR_H + 6
        y = max(10, min(y, self.height() - h - 12))
        self.settings_panel.move(x, y)

    def eventFilter(self, obj, event) -> bool:
        if getattr(self, "_settings_open", False) and self.settings_panel.isVisible():
            et = event.type()
            if et == QEvent.MouseButtonPress:
                try:
                    gp = event.globalPosition().toPoint()
                except Exception:
                    gp = QCursor.pos()
                w = QApplication.widgetAt(gp)
                inside = False
                cur = w
                while cur is not None:
                    if cur is self.settings_panel or cur is getattr(self.topbar, "settings_btn", None):
                        inside = True
                        break
                    cur = cur.parentWidget()
                if not inside:
                    self.hide_settings_panel()
            elif et == QEvent.KeyPress:
                try:
                    if event.key() == Qt.Key_Escape:
                        self.hide_settings_panel()
                        return True
                except Exception:
                    pass
        return super().eventFilter(obj, event)

    def on_search_changed(self, text: str) -> None:
        q = (text or "").strip()
        if self.library.search_query == q:
            return
        self.library.search_query = q
        if q and self.stack.index != 0:
            self.switch_page(0)
        self.library.rebuild()

    # ---------- pages ----------
    def switch_page(self, idx: int) -> None:
        idx = max(0, min(2, idx))
        for i, b in enumerate(self.topbar.tab_btns):
            b.setChecked(i == idx)
        if idx == 1 and not self.schedule._built:
            self.schedule.rebuild()
            self.schedule._built = True
        if idx == 2 and not self.year_page._built:
            self.year_page.rebuild()
            self.year_page._built = True
        if self.stack.index == idx:
            return
        self.stack.set_index(idx, animate=bool(APPEARANCE.get("animations", True)))
        self.notify_glass()

    # ---------- drag/drop state ----------
    def handle_drop(self, card_id: str, target_cat: str, insert_index: int) -> None:
        item = self.item_by_id(card_id)
        if not item or target_cat not in VALID_CATS:
            return
        before_lists = self.all_lists()
        before_overrides = dict(self.overrides)
        before_orders = {k: list(v) for k, v in self.orders.items()}
        old_cat = self.bucket_of(item)
        old_list = before_lists.get(old_cat, [])
        old_index = old_list.index(card_id) if card_id in old_list else -1
        next_lists = {k: list(v) for k, v in before_lists.items()}
        for cid in list(next_lists):
            if card_id in next_lists[cid]:
                next_lists[cid].remove(card_id)
        target_list = next_lists[target_cat]
        if insert_index >= 9999:
            pos = len(target_list)
        else:
            pos = max(0, min(insert_index, len(target_list)))
            if old_cat == target_cat and old_index >= 0 and old_index < pos:
                pos -= 1
            pos = max(0, min(pos, len(target_list)))
        target_list.insert(pos, card_id)
        if target_cat == item.initial:
            self.overrides.pop(card_id, None)
        else:
            self.overrides[card_id] = target_cat
        self.orders = next_lists
        self._cards_version = getattr(self, "_cards_version", 0) + 1
        self.save_state()
        self.library.rebuild(flash_id=card_id)
        title = CAT_BY_ID[target_cat]["title"]
        if old_cat == target_cat:
            msg = f"已把「{item.title}」移到「{title}」第 {pos + 1} 位"
        else:
            msg = f"已把「{item.title}」拖到「{title}」第 {pos + 1} 位"
        scroll_val = self.library.scroll_value()

        def undo() -> None:
            self.overrides = dict(before_overrides)
            self.orders = {k: list(v) for k, v in before_orders.items()}
            self._cards_version = getattr(self, "_cards_version", 0) + 1
            self.save_state()
            self.library.rebuild(flash_id=card_id)
            QTimer.singleShot(0, lambda: self.library.set_scroll_value(scroll_val))
            self.show_toast("已撤销，恢复刚才的位置", 1800)

        self.show_toast(msg, 4800, "撤销", undo)

    def unassign_card(self, card_id: str) -> None:
        item = self.item_by_id(card_id)
        if not item:
            return
        old_orders = {k: list(v) for k, v in self.orders.items()}
        before_over = dict(self.overrides)
        self.overrides.pop(card_id, None)
        for cid in list(self.orders):
            if card_id in self.orders[cid]:
                self.orders[cid].remove(card_id)
        self._cards_version = getattr(self, "_cards_version", 0) + 1
        self.save_state()
        self.library.rebuild(flash_id=card_id)
        msg = f"已把「{item.title}」改回自动归类"
        self.show_toast(
            msg,
            4200,
            "撤销",
            lambda: self._restore_state(before_over, old_orders, card_id),
        )

    def _restore_state(self, overrides: dict, orders: dict, card_id: str | None = None) -> None:
        self.overrides = dict(overrides)
        self.orders = {k: list(v) for k, v in orders.items()}
        self._cards_version = getattr(self, "_cards_version", 0) + 1
        self.save_state()
        self.library.rebuild(flash_id=card_id)
        self.show_toast("已恢复", 1600)

    def pick_wallpaper_for_plan(self, plan: DayPlan) -> CardItem | None:
        """为日历某一天挑选一张已安装的真实 WE 壁纸（按主题/关键词，按日期确定性轮换）。"""
        cache = getattr(self, "_plan_match_cache", None)
        if cache is None:
            cache = self._plan_match_cache = {}
        key = (
            getattr(self, "_cards_version", 0),
            plan.date,
            plan.pack,
            plan.label,
            plan.term,
            plan.trigger,
        )
        if key in cache:
            return cache[key]
        pool = [c for c in self.cards if c.we_entry is not None and Path(c.we_entry).exists()]
        match: CardItem | None = None
        terms = []
        for raw in (plan.label, plan.term):
            t = (raw or "").strip()
            if t and len(t) >= 2 and t not in ("今日专属", "年度轮换"):
                terms.append(t)
        if pool:
            for term in terms:
                hits = [
                    c for c in pool
                    if term in c.title or term in " ".join(c.tags[:5])
                ]
                if hits:
                    hits.sort(key=lambda c: c.title)
                    match = hits[plan.date.toordinal() % len(hits)]
                    break
            target = plan.pack if plan.pack in VALID_CATS else ""
            if match is None and target == "solar-terms" and plan.term:
                # 没装对应节气壁纸时，回退到该节气所属季节的已安装 WE 壁纸，不拿别的节气硬凑
                m = plan.date.month
                target = (
                    "winter" if m in (12, 1, 2) else
                    "spring" if m in (3, 4, 5) else
                    "summer" if m in (6, 7, 8) else "autumn"
                )
            if match is None and target:
                if target == "default":
                    pool_cat = list(pool)
                else:
                    pool_cat = [c for c in pool if self.bucket_of(c) == target]
                    if not pool_cat:
                        inferred = classify_text(
                            f"{plan.label or ''} {plan.term or ''} {plan.message or ''}".strip(), []
                        )
                        if inferred and inferred != UNCATEGORIZED_ID:
                            pool_cat = [c for c in pool if self.bucket_of(c) == inferred or c.initial == inferred]
                if pool_cat:
                    pool_cat.sort(key=lambda c: c.id)
                    match = pool_cat[plan.date.toordinal() % len(pool_cat)]
        cache[key] = match
        return match

    def open_workshop_item(self, item: CardItem) -> None:
        wid = "".join(ch for ch in str(item.workshop_id or "") if ch.isdigit())
        if not wid:
            self.show_toast("这张推荐缺少 Steam 工坊 ID")
            return
        url = we.steam_subscribe_url(wid)
        try:
            if os.name == "nt":
                os.startfile(url)  # type: ignore[attr-defined]
            else:
                import webbrowser
                webbrowser.open(we.workshop_page_url(wid))
            self.show_toast(
                f"已打开 Steam 工坊「{item.title}」：点「订阅」下载完成后，回来再点一次就能设为壁纸",
                6200,
            )
        except Exception:
            self.show_toast(f"打不开 Steam 订阅页，请手动打开：{we.workshop_page_url(wid)}", 6200)

    def apply_card_to_wallpaper(self, item: CardItem) -> tuple[bool, str]:
        """让 Wallpaper Engine 真正应用这张壁纸；绝不用封面图冒充。"""
        if item.online:
            self.open_workshop_item(item)
            return False, f"「{item.title}」还没订阅：已打开 Steam 订阅页，下载完成后再点设为壁纸"
        we_entry = item.we_entry
        if we_entry is not None:
            info = self.we_info or we.detect_wallpaper_engine(scan=False)
            if info is None or info.exe is None:
                return False, "未找到 Steam 版 Wallpaper Engine（AppID 431960），请确认已安装"
            ok, detail = we.apply_project(info, we_entry, monitor=0, verify_timeout=4.0)
            if ok:
                self.we_info = info
                self.we_running = True
                self.we_was_running = True
                self._update_we_ui()
                return True, f"换好了 · Wallpaper Engine 已应用「{item.title}」"
            return False, f"Wallpaper Engine 切换失败：{detail}"
        if item.upload and item.file and Path(item.file).is_file():
            if item.type == "video":
                info = self.we_info or we.detect_wallpaper_engine(scan=False)
                if info is None or info.exe is None:
                    return False, "未找到 Wallpaper Engine，无法播放视频壁纸"
                ok, detail = we.apply_project(info, Path(item.file), monitor=0, verify_timeout=4.0)
                if ok:
                    self.we_running = True
                    self._update_we_ui()
                    return True, f"换好了 · Wallpaper Engine 已应用本地视频「{item.title}」"
                return False, f"Wallpaper Engine 切换失败：{detail}"
            try:
                set_wallpaper(Path(item.file))
                return True, f"换好了 · 已把本地上传图片「{item.title}」设为桌面壁纸"
            except Exception as exc:
                return False, f"设置失败：{exc}"
        return False, "这张壁纸没有可用的 Wallpaper Engine 文件"

    def apply_wallpaper_item(self, card_id: str) -> bool:
        item = self.item_by_id(card_id)
        if not item:
            return False
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            ok, msg = self.apply_card_to_wallpaper(item)
        finally:
            QApplication.restoreOverrideCursor()
        self.show_toast(msg, 4600 if ok else 5200)
        return ok

    def apply_random_wallpaper(self) -> None:
        """随机壁纸：不限节日分类，从库里随机挑一张已安装 / 已上传的壁纸直接换桌面。"""
        pool = [
            c for c in self.cards
            if not c.online and (
                (c.we_entry is not None and Path(c.we_entry).exists())
                or (c.upload and c.file and Path(c.file).is_file())
            )
        ]
        if not pool:
            self.show_toast("壁纸库里还没有可换的壁纸，先上传或订阅几张吧")
            return
        item = random.choice(pool)
        # 多于一张时尽量不重复当前这张
        if len(pool) > 1:
            try:
                info = self.we_info or we.detect_wallpaper_engine(scan=False)
                active = we.current_wallpaper_path(info, monitor=0) if info is not None else ""
                if active and item.we_entry is not None and we.entry_matches_active(item.we_entry, active):
                    others = [c for c in pool if c.id != item.id]
                    if others:
                        item = random.choice(others)
            except Exception:
                pass
        self.apply_wallpaper_item(item.id)

    def activate_card_default(self, card_id: str) -> None:
        """双击卡片：已安装的 Wallpaper Engine 壁纸 / 本地上传直接换桌面；未订阅推荐去订阅页。"""
        item = self.item_by_id(card_id)
        if not item:
            return
        if item.online:
            self.open_workshop_item(item)
            return
        if item.we_entry is not None or (item.upload and item.file and Path(item.file).is_file()):
            self.apply_wallpaper_item(card_id)
            return
        self.open_preview(card_id)

    def open_preview(self, card_id: str) -> None:
        item = self.item_by_id(card_id)
        if not item:
            return
        if item.online:
            # 未订阅推荐：没有本地预览图时直接去 Steam 订阅；有真实预览图则打开预览弹窗
            if not item.file or not Path(item.file).is_file():
                self.open_workshop_item(item)
                return
        elif not item.file or not Path(item.file).is_file():
            return
        dlg = PreviewDialog(self, item)
        dlg.exec()

    # ---------- 工坊冬日推荐在线刷新（后台线程，失败静默回退内置真实清单） ----------
    def _auto_refresh_winter_online(self) -> None:
        if wc.cache_is_fresh(data_dir()) or wc.recent_attempt(data_dir()):
            return
        self.refresh_winter_online(force=False, notify=False)

    def refresh_winter_online(self, force: bool = False, notify: bool = False) -> None:
        if self._online_thread is not None and self._online_thread.is_alive():
            if notify:
                self.show_toast("正在从 Steam 工坊搜索冬日壁纸，请稍候…", 1800)
            return
        if not force and (wc.cache_is_fresh(data_dir()) or wc.recent_attempt(data_dir())):
            return
        if notify:
            self.show_toast("正在联网从 Steam 工坊搜索 winter 相关壁纸…", 2200)
        self._online_worker_done = False
        self._online_worker_result = []
        self._online_notify = notify

        def worker() -> None:
            wc.mark_attempt(data_dir())
            try:
                items = wc.refresh_online_catalog(data_dir(), keyword="winter", limit=12, timeout=4.0)
            except Exception:
                items = []
            self._online_worker_result = items or []
            self._online_worker_done = True

        self._online_thread = threading.Thread(target=worker, name="wc-workshop-refresh", daemon=True)
        self._online_thread.start()
        timer = QTimer(self)
        timer.setInterval(350)
        timer.timeout.connect(self._poll_online_worker)
        self._online_poll_timer = timer
        timer.start()

    def _poll_online_worker(self) -> None:
        if not self._online_worker_done:
            if self._online_thread is not None and not self._online_thread.is_alive():
                self._online_worker_done = True
            else:
                return
        if self._online_poll_timer is not None:
            self._online_poll_timer.stop()
            self._online_poll_timer.deleteLater()
            self._online_poll_timer = None
        items = self._online_worker_result or []
        notify = self._online_notify
        self._online_notify = False
        if not items:
            if notify:
                self.show_toast(
                    "这次没连上 Steam 社区（公司网/代理可能拦截），已保留随包附带的真实冬日工坊推荐",
                    5600,
                )
            return
        old_over = dict(self.overrides)
        old_orders = {k: list(v) for k, v in self.orders.items()}
        self._build_cards()
        ids = set(self._by_id)
        self.overrides = {k: v for k, v in old_over.items() if k in ids and v in VALID_CATS}
        self.orders = {k: [x for x in v if x in ids] for k, v in old_orders.items() if k in VALID_CATS}
        self.library.rebuild()
        self.refresh_today()
        if getattr(self.schedule, "_built", False):
            self.schedule.list.viewport().update()
            self.schedule.host.update()
        if getattr(self.year_page, "_built", False):
            self.year_page.refresh_detail()
        if notify:
            online = sum(1 for c in self.cards if c.online)
            self.show_toast(f"已从 Steam 工坊更新真实冬日推荐，目前共 {online} 个未订阅推荐", 4200)

    # ---------- uploads ----------
    def upload_paths(self, paths: list[Path]) -> None:
        added: list[CardItem] = []
        skipped = 0
        image_ext = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".avif"}
        video_ext = {".mp4", ".webm", ".mov", ".m4v", ".ogv", ".avi"}
        for src in paths:
            try:
                if not src.is_file():
                    skipped += 1
                    continue
                ext = src.suffix.lower()
                if ext in video_ext:
                    kind = "video"
                elif ext in image_ext:
                    kind = "image"
                else:
                    skipped += 1
                    continue
                title = src.stem.strip() or "未命名壁纸"
                uid = uuid.uuid4().hex[:10]
                dest = uploads_dir() / f"{int(time.time() * 1000)}_{uid}{ext}"
                shutil.copy2(src, dest)
                if kind == "video":
                    cache_video_thumb(dest)
                cat = classify_text(title, []) or UNCATEGORIZED_ID
                item = CardItem(
                    id=f"up:{uid}",
                    title=title,
                    type=kind,
                    tags=[],
                    initial=cat,
                    file=dest,
                    upload=True,
                    source="upload",
                    size=dest.stat().st_size,
                )
                self.cards.append(item)
                self._by_id[item.id] = item
                added.append(item)
            except Exception:
                skipped += 1
        if not added:
            self.show_toast("没有可添加的图片或视频（支持 jpg / png / webp / gif / mp4 / webm / mov）")
            return
        self._save_uploads_meta()
        self._cards_version = getattr(self, "_cards_version", 0) + 1
        self.library.rebuild(flash_id=added[0].id)
        auto = sum(1 for c in added if self.bucket_of(c) != UNCATEGORIZED_ID)
        msg = f"已添加 {len(added)} 张壁纸"
        if auto:
            msg += f"，{auto} 张按文件名自动归类"
        if len(added) - auto:
            msg += f"，{len(added) - auto} 张放进了未归类"
        if skipped:
            msg += f"（跳过 {skipped} 个不支持的文件）"
        self.show_toast(msg, 3800)

    def delete_upload(self, card_id: str) -> None:
        item = self.item_by_id(card_id)
        if not item or not item.upload:
            return
        idx = self.cards.index(item) if item in self.cards else -1
        if idx < 0:
            return
        before_over = dict(self.overrides)
        before_orders = {k: list(v) for k, v in self.orders.items()}
        self.cards.pop(idx)
        self._by_id.pop(card_id, None)
        if item.file:
            VIDEO_THUMBS.pop(str(Path(item.file).resolve()), None)
        THUMB_CACHE.clear()
        self.overrides.pop(card_id, None)
        for cid in list(self.orders):
            if card_id in self.orders[cid]:
                self.orders[cid].remove(card_id)
        self._save_uploads_meta()
        self._cards_version = getattr(self, "_cards_version", 0) + 1
        self.save_state()
        self.library.rebuild()
        trash = uploads_dir() / ".trash"
        trash.mkdir(exist_ok=True)
        moved_to = None
        if item.file and item.file.is_file():
            try:
                moved_to = trash / item.file.name
                shutil.move(str(item.file), str(moved_to))
            except Exception:
                moved_to = None

        def undo() -> None:
            if moved_to and moved_to.is_file() and item.file:
                try:
                    shutil.move(str(moved_to), str(item.file))
                except Exception:
                    pass
            self.cards.insert(min(idx, len(self.cards)), item)
            self._by_id[item.id] = item
            self.overrides = dict(before_over)
            self.orders = {k: list(v) for k, v in before_orders.items()}
            self._save_uploads_meta()
            self._cards_version = getattr(self, "_cards_version", 0) + 1
            self.save_state()
            self.library.rebuild(flash_id=item.id)
            self.show_toast(f"已恢复「{item.title}」", 1800)

        self.show_toast(f"已删除「{item.title}」", 4800, "撤销", undo)

    def _prebuild_pages(self) -> None:
        """空闲时预构建排期/年度页；正在播放动画或处于缩小态时先让路，避免掉帧。"""
        try:
            if self._anim is not None or self.stack._group is not None or self.is_mini or not self.isVisible():
                QTimer.singleShot(500, self._prebuild_pages)
                return
            if not self.schedule._built:
                self.schedule.rebuild()
                self.schedule._built = True
            if not self.year_page._built:
                self.year_page.rebuild()
                self.year_page._built = True
        except Exception:
            pass

    def _warm_video_thumbs(self) -> None:
        pending = []
        for c in self.cards:
            if c.upload and c.file and Path(c.file).suffix.lower() in VIDEO_EXTS:
                key = str(Path(c.file).resolve())
                if key not in VIDEO_THUMBS:
                    pending.append(Path(c.file))
        if not pending:
            return
        for pth in pending:
            try:
                cache_video_thumb(pth)
            except Exception:
                pass
        THUMB_CACHE.clear()
        for sec in self.library.sections.values():
            sec.list.viewport().update()
        self.library.update()

    def rescan_all(self) -> None:
        self.show_toast("正在重新扫描 Wallpaper Engine 已安装壁纸与工坊冬日推荐…", 1200)
        QTimer.singleShot(60, self._do_rescan)

    def _do_rescan(self) -> None:
        old_over = dict(self.overrides)
        old_orders = {k: list(v) for k, v in self.orders.items()}
        old_uploads = [c for c in self.cards if c.upload]
        self._build_cards_for_rescan(old_uploads)
        ids = set(self._by_id)
        self.overrides = {k: v for k, v in old_over.items() if k in ids and v in VALID_CATS}
        self.orders = {k: [x for x in v if x in ids] for k, v in old_orders.items() if k in VALID_CATS}
        self.save_state()
        self.library.rebuild()
        self.refresh_today()
        if getattr(self.year_page, "_built", False):
            self.year_page.refresh_detail()
        pending = len(self.items_in(UNCATEGORIZED_ID))
        online = sum(1 for c in self.cards if c.online)
        self.show_toast(f"完成了 · 扫描到 {len(self.cards) - online} 张已装壁纸 + {online} 个冬日工坊推荐，{pending} 张待归类")

    def _build_cards_for_rescan(self, uploads: list[CardItem]) -> None:
        self._build_cards()  # reloads packs + workshop + saved uploads
        # ensure in-memory uploads that might not be saved yet remain
        for u in uploads:
            if u.id not in self._by_id and u.file and Path(u.file).is_file():
                self.cards.append(u)
                self._by_id[u.id] = u

    # ---------- window modes ----------
    def _center_on_screen(self) -> None:
        # 测试钩子：设置 WC_TEST_OFFSCREEN=1 时把窗口放到所有显示器之外，
        # 供离屏截图/冒烟测试使用，正常启动不受影响。
        if os.environ.get("WC_TEST_OFFSCREEN"):
            screens = QApplication.screens()
            if screens:
                min_x = min(s.geometry().x() for s in screens)
                min_y = min(s.geometry().y() for s in screens)
                self.resize(MAIN_W, MAIN_H)
                self.move(min_x - 1600, min_y - 1200)
            return
        screen = QApplication.primaryScreen()
        if not screen:
            return
        geo = screen.availableGeometry()
        w = min(MAIN_W, max(960, geo.width() - 80))
        h = min(MAIN_H, max(620, geo.height() - 80))
        self.resize(w, h)
        self.move(geo.x() + (geo.width() - w) // 2, geo.y() + (geo.height() - h) // 2)

    # ---------- 液态玻璃顶栏 ----------
    def notify_glass(self) -> None:
        """页面内容 / 动画 / 主题变化时，节流刷新顶栏背后的毛玻璃快照。"""
        if getattr(self, "_glass_pending", False):
            return
        if not hasattr(self, "topbar") or self.is_mini or self._ghost_active or self._resize_dir:
            return
        if self._morph_from is not None or self._morph_to is not None:
            return
        self._glass_pending = True
        QTimer.singleShot(16, self._refresh_glass)

    def _window_bg_image(self, w: int, h: int) -> QImage:
        """整窗背景（渐变+环境光）缓存：主题/透明度/光晕/尺寸变化时才重新渲染。"""
        key = (
            w, h, THEME["mode"],
            round(float(APPEARANCE.get("transparency", 0)), 2),
            round(float(APPEARANCE.get("glow", 85)), 2),
        )
        if self._bg_cache_key == key and self._bg_cache_img is not None:
            return self._bg_cache_img
        img = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        pp = QPainter(img)
        pp.setRenderHint(QPainter.Antialiasing, True)
        self._paint_window_bg(pp, w, h)
        pp.end()
        self._bg_cache_key = key
        self._bg_cache_img = img
        return img

    def _paint_window_bg(self, p: QPainter, w: int, h: int) -> None:
        """可调透明度的磨砂底：中性石墨 / 雾白渐变 + 可调强度的环境光。
        透明度由设置滑杆控制，窗口本身具备逐像素透明，可直接透出桌面。"""
        pal = P()
        dark = THEME["mode"] == "dark"
        tr = max(0.0, min(55.0, float(APPEARANCE.get("transparency", 0)))) / 100.0
        bg_a = max(0.58, 1.0 - tr * 0.72 - (tr * tr) * 0.10)
        glow_amt = max(0.0, min(100.0, float(APPEARANCE.get("glow", 85)))) / 100.0

        def _with_a(q: QColor, mul: float) -> QColor:
            out = QColor(q)
            out.setAlpha(max(0, min(255, int(round(out.alpha() * mul)))))
            return out

        grad = QLinearGradient(0, 0, w * 0.18, h)
        grad.setColorAt(0.0, _with_a(QColor(pal["window1"]), bg_a))
        grad.setColorAt(0.55, _with_a(QColor(pal["window1"]).darker(108 if dark else 101), bg_a))
        grad.setColorAt(1.0, _with_a(QColor(pal["window2"]), bg_a))
        p.fillRect(QRectF(0, 0, w, h), grad)
        p.setPen(Qt.NoPen)
        if glow_amt > 0.01:
            # 左上：雾面冷灰光（像 macOS 壁纸里被虚化的天光）
            r1 = max(w, h) * 0.92
            g1 = QRadialGradient(w * 0.12, -h * 0.16, r1)
            g1.setColorAt(0.0, _with_a(pal["glow1"], bg_a * glow_amt))
            g1.setColorAt(0.48, _with_a(pal["glow1"], 0.36 * bg_a * glow_amt))
            g1.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(g1)
            p.drawRect(QRectF(0, 0, w, h))
            # 右上：极淡的暖灰过渡，给中性底一点空气感
            g2 = QRadialGradient(w * 0.94, h * 0.02, max(1.0, w * 0.68))
            g2.setColorAt(0.0, _with_a(pal["glow2"], bg_a * glow_amt))
            g2.setColorAt(0.50, _with_a(pal["glow2"], 0.32 * bg_a * glow_amt))
            g2.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(g2)
            p.drawRect(QRectF(0, 0, w, h))
            # 底部：柔和收暗，让玻璃卡片浮起来
            g3 = QRadialGradient(w * 0.48, h * 1.16, max(1.0, w * 0.74))
            g3.setColorAt(0.0, _with_a(pal["glow3"], bg_a * glow_amt))
            g3.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(g3)
            p.drawRect(QRectF(0, 0, w, h))
            # 左下：极淡冷灰回光，平衡右上暖光，冷暖过渡更高级
            g4 = QRadialGradient(w * 0.04, h * 1.04, max(1.0, w * 0.52))
            g4.setColorAt(0.0, _with_a(pal["glow1"], 0.30 * bg_a * glow_amt))
            g4.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(g4)
            p.drawRect(QRectF(0, 0, w, h))
        # 斜向天光带：一条宽而极淡的柔光斜跨上半区，给液态玻璃的边缘折射
        # 提供可以"弯折"的光线结构；强度随光晕滑杆变化，始终保持克制
        band_a = int((18 if dark else 66) * bg_a * (0.35 + 0.65 * glow_amt))
        if band_a > 1:
            sky = QLinearGradient(0, 0, w * 0.72, h * 0.62)
            sky.setColorAt(0.0, QColor(255, 255, 255, 0))
            sky.setColorAt(0.42, QColor(255, 255, 255, band_a))
            sky.setColorAt(0.62, QColor(255, 255, 255, int(band_a * 0.45)))
            sky.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(QRectF(0, 0, w, h), sky)
        # 顶部轻薄雾光
        haze_a = int((15 if dark else 82) * bg_a * (0.45 + 0.55 * glow_amt))
        haze = QLinearGradient(0, 0, 0, max(1.0, h * 0.30))
        haze.setColorAt(0.0, QColor(255, 255, 255, haze_a))
        haze.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(QRectF(0, 0, w, h * 0.30), haze)
        # 底部轻微暗角（低对比）
        vign = QLinearGradient(0, h * 0.62, 0, h)
        vign.setColorAt(0.0, QColor(0, 0, 0, 0))
        va = int((54 if dark else 18) * bg_a)
        vign.setColorAt(1.0, QColor(0, 0, 0, va) if dark else QColor(60, 60, 67, int(va * 0.75)))
        p.fillRect(QRectF(0, h * 0.62, w, h * 0.38), vign)

    def _refresh_glass(self) -> None:
        self._glass_pending = False
        try:
            if self.is_mini or self._ghost_active or self._resize_dir or not self.isVisible():
                return
            if not self.topbar.isVisible():
                return
            w, h = self.width(), TOPBAR_H
            if w <= 0 or h <= 0:
                return
            # 先画不透明的窗口底（渐变+光晕，走整窗缓存），再叠上页面内容，快照才能完全盖住底下内容实现真模糊
            bpix = self.body.grab(QRect(0, 0, w, h))
            pix = QPixmap(w, h)
            pp = QPainter(pix)
            pp.setRenderHint(QPainter.Antialiasing, True)
            bg = self._window_bg_image(self.width(), self.height())
            pp.drawImage(QRect(0, 0, w, h), bg, QRect(0, 0, w, h))
            pp.drawPixmap(0, 0, bpix)
            pp.end()
            # 缩小再平滑放大：等价于高斯模糊，代价只有几毫秒；柔化程度由设置滑杆控制
            blur_v = max(0.0, min(100.0, float(APPEARANCE.get("blur", 60))))
            div = 4.0 + blur_v / 100.0 * 14.0
            sw, sh = max(1, int(round(w / div))), max(1, int(round(h / div)))
            small = pix.scaled(sw, sh, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            self.topbar.set_backdrop(small)
        except Exception:
            pass

    # ---------- 八向缩放手柄与拖拽变形 ----------
    def _build_resize_handles(self) -> None:
        for d in ("n", "s", "w", "e", "nw", "ne", "sw", "se"):
            hw = ResizeHandle(self, d)
            hw.show()
            self._handles[d] = hw
        self._layout_handles()

    def _layout_handles(self) -> None:
        if not getattr(self, "_handles", None):
            return
        w, h = self.width(), self.height()
        T, C = 6, 9
        geos = {
            "n": QRect(C, 0, max(1, w - 2 * C), T),
            "s": QRect(C, h - T, max(1, w - 2 * C), T),
            "w": QRect(0, C, T, max(1, h - 2 * C)),
            "e": QRect(w - T, C, T, max(1, h - 2 * C)),
            "nw": QRect(0, 0, C, C),
            "ne": QRect(w - C, 0, C, C),
            "sw": QRect(0, h - C, C, C),
            "se": QRect(w - C, h - C, C, C),
        }
        for d, hw in self._handles.items():
            hw.setGeometry(geos[d])
            hw.show()
            hw.raise_()

    def begin_window_move(self) -> None:
        # 窗口移动期间顶栏保持毛玻璃，不熄灭模糊（抓图坐标相对窗口，移动后仍有效）
        self._glass_pending = False

    def _set_ghost_layers(self, on: bool) -> None:
        self._ghost_active = on
        if on:
            self.topbar.hide()
            self.stack.hide()
            self.mini.hide()
            self.grip.hide()
            if self.toast_frame.isVisible():
                self._hide_toast(False)
        self.update()

    def begin_resize_drag(self, direction: str, global_pt: QPoint) -> None:
        if self._anim is not None or self._morph_from is not None or self._ghost_active:
            return
        self._resize_dir = direction
        self._resize_start_pt = QPoint(global_pt)
        self._resize_start_geo = QRect(self.geometry())
        self._resize_origin_geo = QRect(self.geometry())
        self._resize_moved = False
        self._resize_was_mini = self.is_mini
        self._resize_begin_was_mini = self.is_mini

    def _ghost_rect_for(self, start: QRect, direction: str, dx: int, dy: int) -> QRect:
        screen = QApplication.primaryScreen().availableGeometry()
        m = 4
        left, top, right, bottom = start.left(), start.top(), start.right(), start.bottom()
        if "e" in direction:
            right = start.right() + dx
        if "w" in direction:
            left = start.left() + dx
        if "s" in direction:
            bottom = start.bottom() + dy
        if "n" in direction:
            top = start.top() + dy
        # 限制在屏幕内，最小 200×260，避免缩没
        min_w, min_h = 200, 260
        if "w" in direction:
            left = max(screen.left() + m, left)
            if right - left + 1 < min_w:
                left = right - min_w + 1
        else:
            right = max(left + min_w - 1, right)
        if "n" in direction:
            top = max(screen.top() + m, top)
            if bottom - top + 1 < min_h:
                top = bottom - min_h + 1
        else:
            bottom = max(top + min_h - 1, bottom)
        right = min(screen.right() - m, right)
        bottom = min(screen.bottom() - m, bottom)
        if "w" in direction:
            left = max(screen.left() + m, right - max(min_w, right - left + 1) + 1)
        if "n" in direction:
            top = max(screen.top() + m, bottom - max(min_h, bottom - top + 1) + 1)
        w = max(min_w, right - left + 1)
        h = max(min_h, bottom - top + 1)
        return QRect(int(left), int(top), int(w), int(h))

    def resize_drag_move(self, global_pt: QPoint) -> None:
        if not self._resize_dir:
            return
        dx = global_pt.x() - self._resize_start_pt.x()
        dy = global_pt.y() - self._resize_start_pt.y()
        if not self._resize_moved and abs(dx) + abs(dy) <= 2:
            return
        if not self._resize_moved:
            self._resize_moved = True
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            self._set_ghost_layers(True)
        rect = self._ghost_rect_for(self._resize_start_geo, self._resize_dir, dx, dy)
        self._ghost_compact = rect.width() < 330 or rect.height() < 380
        if rect != self.geometry():
            self.setGeometry(rect)
        self.update()

    def end_resize_drag(self) -> None:
        if not self._resize_dir:
            return
        was_moved = self._resize_moved
        was_mini = self._resize_was_mini
        self._resize_dir = None
        self._resize_moved = False
        if not was_moved:
            return
        rect = QRect(self.geometry())
        is_small = rect.width() < MAIN_MIN_W or rect.height() < MAIN_MIN_H
        if was_mini:
            if is_small:
                # 缩小版被拖动后仍是小尺寸：吸附或回到标准缩小尺寸
                self._settle_mini_after_resize(rect)
            else:
                # 从缩小版直接拖大：脱离 Wallpaper Engine，变成独立主界面
                self.is_mini = False
                self.mini_attached = False
                self.detached_by_user = True
                self._settle_main_after_resize(rect, from_mini=True)
        else:
            if is_small:
                # 主界面缩到阈值以下：自动收成缩小版并贴合 Wallpaper Engine
                self._normal_geo = QRect(self._resize_origin_geo)
                self._settle_mini_from_main(rect)
            else:
                self._settle_main_after_resize(rect, from_mini=False)

    def _fit_main_rect(self, rect: QRect) -> QRect:
        screen = QApplication.primaryScreen().availableGeometry()
        w = max(MAIN_MIN_W, min(rect.width(), screen.width() - 8))
        h = max(MAIN_MIN_H, min(rect.height(), screen.height() - 8))
        x = max(screen.left() + 4, min(rect.x(), screen.right() - w - 3))
        y = max(screen.top() + 4, min(rect.y(), screen.bottom() - h - 3))
        return QRect(x, y, w, h)

    def _settle_main_after_resize(self, rect: QRect, from_mini: bool) -> None:
        target = self._fit_main_rect(rect)
        self.setMinimumSize(0, 0)
        self.setMaximumSize(16777215, 16777215)

        def finish() -> None:
            self._ghost_active = False
            self.is_mini = False
            self.mini_attached = False
            self.mini.hide()
            self.setGeometry(target)
            self.setMinimumSize(MAIN_MIN_W, MAIN_MIN_H)
            self.topbar.show()
            self.stack.show()
            self.topbar.raise_()
            self._layout_handles()
            self._normal_geo = QRect(target)
            self._ghost_compact = False
            self._update_we_ui()
            self.hide_ghost_show_main()
            self.activateWindow()
            self.notify_glass()
            if not self.schedule._built or not self.year_page._built:
                QTimer.singleShot(450, self._prebuild_pages)

        if target != self.geometry():
            self._animate_geometry(target, finish, 200)
        else:
            finish()

    def hide_ghost_show_main(self) -> None:
        self._ghost_active = False
        self.topbar.show()
        self.topbar.raise_()
        self.stack.show()
        self.mini.hide()
        self._layout_handles()
        self.update()

    def _settle_mini_from_main(self, rect: QRect) -> None:
        self.is_mini = True
        self.detached_by_user = False
        self.mini_attached = self._we_window_rect() is not None
        self.refresh_today()
        self._update_we_ui()
        target = self._mini_target_rect()

        def finish() -> None:
            self._ghost_active = False
            self._ghost_compact = False
            self.setGeometry(target)
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            self.setFixedSize(MINI_W, MINI_H)
            self.topbar.hide()
            self.stack.hide()
            self.mini.show()
            self.mini.refresh_clock()
            self.mini.update()
            self._layout_handles()
            self._update_we_ui()
            self._note_toggle()
            self.update()

        self._animate_geometry(target, finish, 260)

    def _settle_mini_after_resize(self, rect: QRect) -> None:
        screen = QApplication.primaryScreen().availableGeometry()
        we_rect = self._we_window_rect()
        attached = False
        if we_rect is not None:
            dx = max(we_rect.left() - rect.right(), rect.left() - we_rect.right(), 0)
            dy = max(we_rect.top() - rect.bottom(), rect.top() - we_rect.bottom(), 0)
            attached = (dx * dx + dy * dy) ** 0.5 <= 130
        if attached:
            self.detached_by_user = False
            self.mini_attached = True
            self._dock_side = "right" if rect.center().x() >= we_rect.center().x() else "left"
            self._dock_dy = self._snap_dock_dy(we_rect, rect)
            target = self._dock_rect(we_rect)
        else:
            self.detached_by_user = True
            self.mini_attached = False
            x = max(screen.left() + 8, min(rect.x(), screen.right() - MINI_W - 8))
            y = max(screen.top() + 8, min(rect.y(), screen.bottom() - MINI_H - 8))
            target = QRect(x, y, MINI_W, MINI_H)

        def finish() -> None:
            self._ghost_active = False
            self._ghost_compact = False
            self.setGeometry(target)
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            self.setFixedSize(MINI_W, MINI_H)
            self.mini.show()
            self.mini.refresh_clock()
            self.mini.update()
            self._layout_handles()
            self._update_we_ui()
            self.update()

        self._animate_geometry(target, finish, 210)

    # ---------- Wallpaper Engine 窗口实时跟随 ----------
    def _win_rect_of(self, hwnd: int) -> QRect | None:
        try:
            import ctypes.wintypes as wt
            user32 = ctypes.windll.user32
            if not hwnd or not user32.IsWindow(hwnd) or user32.IsIconic(hwnd):
                return None
            rect = wt.RECT()
            if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return None
            w = int(rect.right - rect.left)
            h = int(rect.bottom - rect.top)
            if w < 120 or h < 100:
                return None
            return QRect(int(rect.left), int(rect.top), w, h)
        except Exception:
            return None

    def _refresh_we_hwnd(self) -> int | None:
        try:
            wins = we.find_wallpaper_engine_windows()
        except Exception:
            wins = []
        if wins:
            self._we_hwnd = wins[0][0]
        else:
            hwnd = self._we_hwnd
            if hwnd:
                try:
                    if not ctypes.windll.user32.IsWindow(hwnd):
                        self._we_hwnd = None
                except Exception:
                    self._we_hwnd = None
        return self._we_hwnd

    def _we_window_rect(self) -> QRect | None:
        hwnd = self._we_hwnd
        if hwnd:
            rect = self._win_rect_of(hwnd)
            if rect is not None:
                return rect
        hwnd = self._refresh_we_hwnd()
        if not hwnd:
            return None
        return self._win_rect_of(hwnd)

    def _dock_rect(self, we_rect: QRect, side: str | None = None, dy: int | None = None) -> QRect:
        """按吸附侧边与纵向偏移计算缩小版位置：支持贴着 WE 的最上 / 中间 / 最下方跟随。"""
        screen = QApplication.primaryScreen().availableGeometry()
        side = side or getattr(self, "_dock_side", "right")
        if dy is None:
            dy = getattr(self, "_dock_dy", None)
            if dy is None:
                dy = (we_rect.height() - MINI_H) // 2
        dy = max(0, min(int(dy), max(0, we_rect.height() - MINI_H)))
        gap = 10
        if side == "left":
            x = we_rect.left() - gap - MINI_W
            if x < screen.left() + 8:
                x = we_rect.right() + gap
        else:
            x = we_rect.right() + gap
            if x + MINI_W > screen.right() - 7:
                x = we_rect.left() - gap - MINI_W
        x = max(screen.left() + 8, min(x, screen.right() - MINI_W - 8))
        y = we_rect.top() + dy
        y = max(screen.top() + 8, min(y, screen.bottom() - MINI_H - 8))
        return QRect(x, y, MINI_W, MINI_H)

    @staticmethod
    def _snap_dock_dy(we_rect: QRect, mine: QRect) -> int:
        max_dy = max(0, we_rect.height() - MINI_H)
        rel = mine.y() - we_rect.top()
        center_dy = max_dy // 2
        if abs(rel) <= 54:
            return 0
        if abs(rel - max_dy) <= 54:
            return max_dy
        if abs(rel - center_dy) <= 46:
            return center_dy
        return max(0, min(rel, max_dy))

    def _mini_target_rect(self) -> QRect:
        we_rect = self._we_window_rect()
        screen = QApplication.primaryScreen().availableGeometry()
        if we_rect is not None:
            geo = self.geometry()
            # 从主界面缩小时：自动吸附到离主界面最近的一侧，默认垂直居中
            self._dock_side = "left" if geo.center().x() < we_rect.center().x() else "right"
            self._dock_dy = (we_rect.height() - MINI_H) // 2
            return self._dock_rect(we_rect)
        # 没有 WE 窗口：原地缩小（围绕当前窗口中心），不再强制跳到屏幕右下角
        geo = self.geometry()
        x = geo.center().x() - MINI_W // 2
        y = geo.center().y() - MINI_H // 2
        x = max(screen.left() + 8, min(x, screen.right() - MINI_W - 8))
        y = max(screen.top() + 8, min(y, screen.bottom() - MINI_H - 8))
        return QRect(x, y, MINI_W, MINI_H)

    def _animate_geometry(self, target: QRect, on_finish, ms: int = 250) -> None:
        if self._anim is not None:
            try:
                self._anim.stop()
                self._anim.deleteLater()
            except Exception:
                pass
            self._anim = None
        easing = bezier_ease(0.22, 1.0, 0.36, 1.0)
        anim = QPropertyAnimation(self, b"geometry")
        anim.setDuration(ms)
        anim.setEasingCurve(easing)
        anim.setStartValue(self.geometry())
        anim.setEndValue(target)
        self._anim_easing = easing
        self._morph_t = 0.0
        self._morph_lin = 0.0

        def on_value(_value) -> None:
            try:
                dur = max(1, anim.duration())
                lin = max(0.0, min(1.0, anim.currentTime() / dur))
                self._morph_lin = lin
                self._morph_t = max(0.0, min(1.0, easing.valueForProgress(lin)))
            except Exception:
                pass
            self.update()

        anim.valueChanged.connect(on_value)

        def finish() -> None:
            self._anim = None
            try:
                anim.deleteLater()
            except Exception:
                pass
            on_finish()

        anim.finished.connect(finish)
        self._anim = anim
        anim.start()

    def _draw_morph_cover(self, p: QPainter, pix: QPixmap | None, area: QRectF, src_size: QSize | None, opacity: float = 1.0) -> None:
        """缩放过渡：用清晰快照按 cover 方式铺满当前窗口，只做等比缩放与裁切，
        不再用高度模糊底图糊成一团；交叉淡入时也保持边缘清晰。"""
        if pix is None or pix.isNull() or opacity <= 0.004:
            return
        if src_size is None or not src_size.isValid() or src_size.width() <= 0 or src_size.height() <= 0:
            dpr = pix.devicePixelRatio() or 1.0
            sw, sh = pix.width() / dpr, pix.height() / dpr
        else:
            sw, sh = float(src_size.width()), float(src_size.height())
        w, h = max(1.0, area.width()), max(1.0, area.height())
        scale = max(w / sw, h / sh)
        dw, dh = sw * scale, sh * scale
        x = area.left() + (w - dw) / 2.0
        y = area.top() + (h - dh) / 2.0
        draw_pix_fill(p, pix, QRectF(x, y, dw, dh), opacity)

    def _render_mini_shot(self) -> QPixmap:
        """把缩小版界面离屏渲染成一张带圆角底色的快照。"""
        mini = self.mini
        body = self.body
        body_lay = body.layout()
        body_lay.removeWidget(mini)
        mini.setParent(self)
        mini.setGeometry(0, 0, MINI_W, MINI_H)
        mini.show()
        mini.ensurePolished()
        if mini.layout() is not None:
            mini.layout().activate()
        dpr = self.devicePixelRatioF() or 1.0
        pm = QPixmap(max(1, int(MINI_W * dpr)), max(1, int(MINI_H * dpr)))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        pal = P()
        rect = QRectF(0, 0, MINI_W, MINI_H).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, 20, 20)
        p.setClipPath(path)
        self._paint_window_bg(p, MINI_W, MINI_H)
        p.setClipping(False)
        mini.render(p, QPoint(0, 0))
        pen = QPen(pal["border"])
        pen.setWidthF(1.0)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.end()
        mini.hide()
        mini.setParent(body)
        body_lay.addWidget(mini)
        mini.hide()
        return pm

    def shrink_to_mini(self, auto: bool = False) -> None:
        if self.is_mini:
            return
        if hasattr(self, "settings_panel") and self.settings_panel.isVisible():
            self.hide_settings_panel()
        # 先抓当前主界面快照：缩放期间只画这张图，不再重排几百张卡片
        shot = self.grab()
        from_size = QSize(self.width(), self.height())
        self._normal_geo = self.geometry()
        self.is_mini = True
        if not auto:
            self._note_toggle()
        self.detached_by_user = False
        target = self._mini_target_rect()
        self.mini_attached = self._we_window_rect() is not None
        self.refresh_today()
        self._update_we_ui()
        mini_shot = self._render_mini_shot()
        self.topbar.hide()
        self.stack.hide()
        self.mini.hide()
        self.grip.hide()
        for hw in self._handles.values():
            hw.hide()
        if self.toast_frame.isVisible():
            self._hide_toast(False)
        self.setMinimumSize(0, 0)
        self.setMaximumSize(16777215, 16777215)
        self._morph_from = shot
        self._morph_to = mini_shot
        self._morph_from_size = from_size
        self._morph_to_size = QSize(MINI_W, MINI_H)
        self._morph_expanding = False
        self._morph_t = 0.0
        self._morph_lin = 0.0
        self.update()

        def done() -> None:
            self._morph_from = None
            self._morph_to = None
            self._morph_from_size = QSize()
            self._morph_to_size = QSize()
            self.setGeometry(target)
            self.setFixedSize(MINI_W, MINI_H)
            self.mini.show()
            self.mini.refresh_clock()
            self.mini.update()
            self._layout_handles()
            self._update_we_ui()
            self.update()

        self._animate_geometry(target, done, 230)

    def expand_from_mini(self) -> None:
        if not self.is_mini:
            return
        mini_shot = self.grab()
        start_rect = self.geometry()
        screen = QApplication.primaryScreen().availableGeometry()
        if self._normal_geo and self._normal_geo.isValid():
            target = self._normal_geo
        else:
            w = min(MAIN_W, max(960, screen.width() - 80))
            h = min(MAIN_H, max(620, screen.height() - 80))
            target = QRect(screen.x() + (screen.width() - w) // 2, screen.y() + (screen.height() - h) // 2, w, h)
        target = target.intersected(screen)
        if target.width() < MAIN_MIN_W or target.height() < MAIN_MIN_H:
            target = QRect(target.x(), target.y(), max(target.width(), MAIN_MIN_W), max(target.height(), MAIN_MIN_H))

        # 隐藏状态下在目标尺寸完成布局，离屏渲染一张清晰的主界面快照
        self.hide()
        self.mini.hide()
        for hw in self._handles.values():
            hw.hide()
        self.setMinimumSize(0, 0)
        self.setMaximumSize(16777215, 16777215)
        self.is_mini = False
        self.mini_attached = False
        self.setGeometry(target)
        self.topbar.setGeometry(0, 0, target.width(), TOPBAR_H)
        self.topbar.show()
        self.stack.show()
        self._update_we_ui()
        self.ensurePolished()
        lay = self.layout()
        if lay is not None:
            lay.activate()
        app = QApplication.instance()
        if app is not None:
            app.processEvents(QEventLoop.ExcludeUserInputEvents)
        dpr = self.devicePixelRatioF() or 1.0
        main_pix = QPixmap(max(1, int(target.width() * dpr)), max(1, int(target.height() * dpr)))
        main_pix.setDevicePixelRatio(dpr)
        main_pix.fill(Qt.transparent)
        pp = QPainter(main_pix)
        self.render(pp, QPoint(0, 0))
        pp.end()

        # 动画期间只显示两张快照交叉过渡：缩小版 → 放大后的主界面
        self.topbar.hide()
        self.stack.hide()
        self.grip.hide()
        self.mini.hide()
        for hw in self._handles.values():
            hw.hide()
        self.setGeometry(start_rect)
        self._morph_from = mini_shot
        self._morph_to = main_pix
        self._morph_from_size = QSize(start_rect.width(), start_rect.height())
        self._morph_to_size = QSize(target.width(), target.height())
        self._morph_expanding = True
        self._morph_t = 0.0
        self._morph_lin = 0.0
        self.show()
        self.raise_()
        self.update()

        def done() -> None:
            self._morph_from = None
            self._morph_to = None
            self._morph_from_size = QSize()
            self._morph_to_size = QSize()
            self.setGeometry(target)
            self.is_mini = False
            self._note_toggle()
            self.mini_attached = False
            self.setMinimumSize(MAIN_MIN_W, MAIN_MIN_H)
            self.topbar.setGeometry(0, 0, target.width(), TOPBAR_H)
            self.topbar.show()
            self.topbar.raise_()
            self.stack.show()
            self._layout_handles()
            self._normal_geo = QRect(target)
            self._update_we_ui()
            self.update()
            self.activate_window_safe()
            self.notify_glass()
            QTimer.singleShot(40, self.notify_glass)
            if not self.schedule._built or not self.year_page._built:
                QTimer.singleShot(450, self._prebuild_pages)

        self._animate_geometry(target, done, 250)

    def _note_toggle(self) -> None:
        now = time.time()
        self._toggle_times = [t for t in self._toggle_times if now - t <= 60.0]
        self._toggle_times.append(now)
        if len(self._toggle_times) >= 10 and now - self._egg_shown_at > 60.0:
            self._toggle_times.clear()
            self._egg_shown_at = now
            QTimer.singleShot(120, self._show_egg)

    def _show_egg(self) -> None:
        dlg = EggDialog(self)
        dlg.exec()

    def start_mini_drag(self) -> None:
        if not self.is_mini:
            return
        # 先暂停跟随，真正拖动后才脱离，单纯点一下背景不会误脱开
        self._mini_dragging = True
        self._mini_moved = False
        self._mini_was_attached = bool(self.mini_attached)

    def mini_drag_moved(self) -> None:
        if not self.is_mini or self._mini_moved:
            return
        self._mini_moved = True
        if self.mini_attached or not self.detached_by_user:
            self.detached_by_user = True
            self.mini_attached = False
            self._update_we_ui()

    def finish_mini_drag(self) -> None:
        self._mini_dragging = False
        if not self.is_mini or not getattr(self, "_mini_moved", False):
            return
        we_rect = self._we_window_rect()
        mine = QRect(self.frameGeometry())
        if we_rect is not None:
            # 距离 Wallpaper Engine 窗口 135px 以内自动吸附，并记住拖到侧边的最上 / 最下位置
            dx = max(we_rect.left() - mine.right(), mine.left() - we_rect.right(), 0)
            dy = max(we_rect.top() - mine.bottom(), mine.top() - we_rect.bottom(), 0)
            dist = (dx * dx + dy * dy) ** 0.5
            if dist <= 135:
                self.detached_by_user = False
                self.mini_attached = True
                self._dock_side = "right" if mine.center().x() >= we_rect.center().x() else "left"
                self._dock_dy = self._snap_dock_dy(we_rect, mine)
                target = self._dock_rect(we_rect)
                self._update_we_ui()
                if target != self.geometry():
                    self._animate_geometry(target, lambda: (self._update_we_ui(), self.update()), 180)
                else:
                    self.update()
                return
        was_attached = bool(getattr(self, "_mini_was_attached", False))
        self.detached_by_user = True
        self.mini_attached = False
        self._update_we_ui()
        if was_attached:
            # 脱离动效：先向外轻弹一下，再回落，明确“已和 WE 分开”
            cur = QRect(self.geometry())
            push = QRect(cur)
            if we_rect is not None:
                if mine.center().x() >= we_rect.center().x():
                    push.translate(14, 0)
                else:
                    push.translate(-14, 0)
            else:
                push.translate(0, -10)
            screen = QApplication.primaryScreen().availableGeometry()
            push.setX(max(screen.left() + 8, min(push.x(), screen.right() - MINI_W - 8)))
            push.setY(max(screen.top() + 8, min(push.y(), screen.bottom() - MINI_H - 8)))
            self._animate_geometry(push, lambda: self._animate_geometry(cur, lambda: self.update(), 160), 110)
            self.show_toast("已脱离 Wallpaper Engine · 自由摆放", 1700)
        self.update()

    def attach_to_we(self) -> None:
        rect = self._we_window_rect()
        if rect is None:
            self.show_toast("没有检测到 Wallpaper Engine 窗口，请先把 WE 主界面打开")
            return
        self.detached_by_user = False
        self.mini_attached = True
        mine = QRect(self.frameGeometry())
        self._dock_side = "right" if mine.center().x() >= rect.center().x() else "left"
        self._dock_dy = self._snap_dock_dy(rect, mine)
        target = self._dock_rect(rect)
        self._update_we_ui()
        if target != self.geometry():
            self._animate_geometry(target, lambda: (self._update_we_ui(), self.update()), 190)
        else:
            self.update()

    def _follow_we_rect(self, we_rect: QRect) -> None:
        if not self.is_mini or not self.mini_attached or self.detached_by_user:
            return
        target = self._dock_rect(we_rect)
        if self.geometry() != target:
            self.setGeometry(target)

    def _follow_we(self, we_rect: QRect | None = None) -> None:
        if not self.is_mini or not self.mini_attached:
            return
        if we_rect is None:
            we_rect = self._we_window_rect()
        if we_rect is None:
            return
        self._follow_we_rect(we_rect)

    def _follow_tick(self) -> None:
        """16ms 高频跟随：只读缓存句柄的窗口矩形，不枚举进程/窗口，拖动 WE 时也保持贴住。"""
        if not self.is_mini or not self.mini_attached or self.detached_by_user or self.game_mode:
            return
        if self._mini_dragging or self._resize_dir or self._ghost_active or self._anim is not None:
            return
        hwnd = self._we_hwnd
        if not hwnd:
            return
        rect = self._win_rect_of(hwnd)
        if rect is None:
            return
        self._follow_we_rect(rect)

    def _tick_we(self) -> None:
        if self.game_mode:
            return
        try:
            running = we.is_wallpaper_engine_running()
        except Exception:
            running = False
        if self.we_was_running and not running and self.mini_attached and self.is_mini and not self.detached_by_user:
            # 贴合状态下 Wallpaper Engine 关闭 → 插件一起关闭
            self.close()
            return
        self.we_running = running
        self.we_was_running = running
        hwnd = self._refresh_we_hwnd()
        rect = self._win_rect_of(hwnd) if (running and hwnd) else None
        we_ui_visible = bool(running and rect is not None)
        if not we_ui_visible:
            # 只有 WE 主窗口真正出现的一次会话才自动缩小；用户手动放大后不会被强行再缩回去
            self._auto_shrunk_for_we = False
        if self.is_mini and not self.detached_by_user and not self._mini_dragging:
            if rect is not None:
                self.mini_attached = True
                self._follow_we_rect(rect)
            elif running:
                self.mini_attached = False
        # 检测到 Wallpaper Engine 主界面正在运行 → 主窗口自动缩小并贴合到 WE 旁边
        if (
            we_ui_visible
            and not self.is_mini
            and not self._auto_shrunk_for_we
            and not self.game_mode
            and self.isVisible()
            and not self.isMinimized()
            and self._anim is None
            and not self._ghost_active
            and not self._resize_dir
            and not getattr(self, "_mini_arg", False)
            and not (hasattr(self, "stack") and self.stack.index == 3)
        ):
            self._auto_shrunk_for_we = True
            self.shrink_to_mini(auto=True)
        self._update_we_ui()

    def activate_window_safe(self) -> None:
        try:
            self.activateWindow()
        except Exception:
            pass

    def _update_we_ui(self) -> None:
        running = self.we_running
        self.topbar.set_status("Wallpaper Engine 已连接" if running else "Wallpaper Engine 未打开", running)
        if self.mini_attached and running:
            self.mini.status_lbl.setText("● 已贴合 Wallpaper Engine")
            self.mini.status_lbl.setStyleSheet(f"font-size: 10px; font-weight: 600; color: {P()['ok']};")
            self.mini.attach_btn.hide()
        elif self.detached_by_user:
            self.mini.status_lbl.setText("● 已脱离 · 自由摆放")
            self.mini.status_lbl.setStyleSheet(f"font-size: 10px; font-weight: 600; color: {P()['warn']};")
            self.mini.attach_btn.show()
        elif running:
            self.mini.status_lbl.setText("● Wallpaper Engine 已运行（主窗口未打开）")
            self.mini.status_lbl.setStyleSheet(f"font-size: 10px; font-weight: 600; color: {P()['muted']};")
            self.mini.attach_btn.hide()
        else:
            self.mini.status_lbl.setText("● Wallpaper Engine 未打开")
            self.mini.status_lbl.setStyleSheet(f"font-size: 10px; font-weight: 600; color: {P()['muted']};")
            self.mini.attach_btn.hide()

    # ---------- tray / game mode ----------
    def _build_tray(self) -> None:
        menu = QMenu()
        menu.setStyleSheet(app_qss())
        self._tray_menu = menu
        act_show = QAction("打开壁纸日历", self)
        act_show.triggered.connect(self.exit_game_mode)
        act_game = QAction("游戏模式", self)
        act_game.triggered.connect(self.enter_game_mode)
        act_quit = QAction("退出", self)
        act_quit.triggered.connect(self._quit)
        menu.addAction(act_show)
        menu.addAction(act_game)
        menu.addSeparator()
        menu.addAction(act_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_activated)

    def _tray_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.exit_game_mode()

    def enter_game_mode(self) -> None:
        if self.game_mode:
            return
        self.game_mode = True
        self.clock_timer.setInterval(30000)
        self.we_timer.stop()
        self.hide()
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.showMessage(
                "游戏模式已开启",
                "已暂停界面刷新与 Wallpaper Engine 跟随，点托盘图标恢复。",
                QSystemTrayIcon.Information,
                3200,
            )

    def exit_game_mode(self) -> None:
        self.game_mode = False
        self.clock_timer.setInterval(1000)
        self.we_timer.start()
        if not self.isVisible():
            self.show()
        if self.is_mini:
            self.raise_()
        else:
            self.raise_()
            self.activateWindow()
        self.refresh_today()
        self._tick_we()

    def _quit(self) -> None:
        self.tray.hide()
        QApplication.quit()

    # ---------- toast / clock / paint ----------
    def _refresh_toast_style(self) -> None:
        dark = THEME["mode"] == "dark"
        self.toast_frame.tint = QColor(32, 33, 38, 247) if dark else QColor(252, 252, 253, 249)
        self.toast_frame.update()
        self.toast_label.setStyleSheet(f"color: {P()['qss_toast_fg']}; font-size: 13px; font-weight: 600; background: transparent;")
        self.toast_action.setStyleSheet(
            pill_style(True)
            + " QPushButton { padding: 0 12px; border-radius: 13px; font-size: 11.5px; min-height: 26px; max-height: 26px; }"
        )

    def _stop_toast_anim(self) -> None:
        for attr in ("_toast_pos_anim", "_toast_op_anim"):
            anim = getattr(self, attr, None)
            if anim is not None:
                try:
                    anim.stop()
                    anim.deleteLater()
                except Exception:
                    pass
                setattr(self, attr, None)

    @staticmethod
    def _toast_kind(text: str, action_label: str | None) -> str:
        if any(w in text for w in ("失败", "没有", "未找到", "打不开", "无法", "缺少", "错误", "请先", "暂无", "不能")):
            return "warn"
        if action_label == "撤销":
            return "info"
        if text.startswith("正在"):
            return "info"
        if text.startswith(("已", "换好了", "完成了")) or "完成" in text or "换好" in text:
            return "ok"
        return "info"

    def _toast_topbar_gap(self) -> tuple[int, int]:
        """顶栏里标签胶囊与右侧状态/按钮之间的空白区间（用于把提示条放在最上方居中）。"""
        if self.is_mini or not hasattr(self, "topbar"):
            return (0, 0)
        try:
            box = getattr(self.topbar, "search_box", None)
            if box is not None:
                left_r = box.geometry().right() + 12
            else:
                left_r = self.topbar.tabs_wrap.geometry().right() + 12
            status_l = self.topbar.status_wrap.geometry().left() - 12
            return (left_r, status_l)
        except Exception:
            return (0, 0)

    def _layout_toast(self) -> None:
        text = self._toast_text or ""
        has_action = bool(self._toast_action_label)
        f = font(13)
        fm = QFontMetrics(f)
        natural = fm.horizontalAdvance(text) + 2
        af = font(12)
        afm = QFontMetrics(af)
        act_w = max(52, afm.horizontalAdvance(self._toast_action_label or "") + 26) if has_action else 0
        if has_action:
            self.toast_action.setText(self._toast_action_label or "")
            self.toast_action.setFixedSize(act_w, 26)
        extra_action = (10 + act_w) if has_action else 0
        if self.is_mini:
            max_frame = max(190, self.width() - 20)
            min_frame = 194
        else:
            gap_l, gap_r = self._toast_topbar_gap()
            gap_w = gap_r - gap_l
            if gap_w >= 300:
                max_frame = max(300, min(460, gap_w))
                min_frame = 288
            else:
                max_frame = max(288, min(640, self.width() - 72))
                min_frame = 288
        label_max = max(96, max_frame - 16 - 14 - 22 - 10 - extra_action)
        wrap = natural > label_max
        if wrap:
            label_w = int(label_max)
            br = fm.boundingRect(QRect(0, 0, label_w, 1000), int(Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignVCenter), text)
            label_h = int(max(fm.height(), br.height())) + 4
        else:
            label_w = int(max(24, natural))
            label_h = int(fm.height()) + 2
        self.toast_label.setWordWrap(wrap)
        self.toast_label.setFixedSize(label_w, label_h)
        frame_w = 16 + 22 + 10 + label_w + extra_action + 14
        frame_w = int(max(min_frame, min(max_frame, frame_w)))
        frame_h = int(max(46, label_h + 22))
        self.toast_frame.setFixedSize(frame_w, frame_h)

    def _toast_target_pos(self) -> QPoint:
        w = self.toast_frame.width()
        h = self.toast_frame.height()
        if not self.is_mini:
            gap_l, gap_r = self._toast_topbar_gap()
            gap_w = gap_r - gap_l
            if gap_w >= 300 and w <= gap_w:
                # 主窗口够宽时：直接嵌在顶栏最上方的空白区，像系统顶栏通知
                x = gap_l + (gap_w - w) // 2
                y = max(6, (TOPBAR_H - h) // 2)
                return QPoint(max(6, min(x, self.width() - w - 6)), max(6, y))
        x = max(6, (self.width() - w) // 2)
        y = 8 if self.is_mini else TOPBAR_H + 10
        y = max(6, min(y, self.height() - h - 6))
        return QPoint(x, y)

    def show_toast(self, text: str, ms: int = 1600, action_label: str | None = None, action=None) -> None:
        # 提示条快速消失：普通消息最多 1.8 秒；带「撤销」等动作按钮的留 4.2 秒供点击
        if action_label and action:
            ms = min(int(ms), 4200)
        else:
            ms = min(int(ms), 1800)
        self._refresh_toast_style()
        self._stop_toast_anim()
        self._toast_text = text
        self._toast_action_label = action_label if (action_label and action) else None
        self.toast_label.setText(text)
        self._toast_cb = action
        if self._toast_action_label:
            self.toast_action.show()
        else:
            self.toast_action.hide()
        self.toast_icon.set_kind(self._toast_kind(text, self._toast_action_label))
        self._layout_toast()
        target = self._toast_target_pos()
        start = QPoint(target.x(), max(4, target.y() - 10))
        self.toast_frame.move(start)
        self._toast_effect.setOpacity(0.0)
        self.toast_frame.show()
        self.toast_frame.raise_()
        if not APPEARANCE.get("animations", True):
            self.toast_frame.move(target)
            self._toast_effect.setOpacity(1.0)
            self._toast_timer.setInterval(max(800, ms))
            self._toast_timer.start()
            return
        pos_anim = QPropertyAnimation(self.toast_frame, b"pos", self)
        pos_anim.setDuration(220)
        pos_anim.setEasingCurve(QEasingCurve.OutCubic)
        pos_anim.setStartValue(start)
        pos_anim.setEndValue(target)
        op_anim = QPropertyAnimation(self._toast_effect, b"opacity", self)
        op_anim.setDuration(180)
        op_anim.setEasingCurve(QEasingCurve.OutCubic)
        op_anim.setStartValue(0.0)
        op_anim.setEndValue(1.0)
        self._toast_pos_anim = pos_anim
        self._toast_op_anim = op_anim
        pos_anim.start()
        op_anim.start()
        self._toast_timer.setInterval(max(800, ms))
        self._toast_timer.start()

    def _toast_action_clicked(self) -> None:
        cb = self._toast_cb
        self._hide_toast(False)
        if cb:
            cb()

    def _hide_toast(self, animate: bool = True) -> None:
        if self._toast_timer.isActive():
            self._toast_timer.stop()
        self._toast_cb = None
        if not self.toast_frame.isVisible():
            return
        self._stop_toast_anim()
        if not animate or not APPEARANCE.get("animations", True):
            self.toast_frame.hide()
            self._toast_effect.setOpacity(1.0)
            return
        cur = self.toast_frame.pos()
        up = QPoint(cur.x(), max(4, cur.y() - 8))
        pos_anim = QPropertyAnimation(self.toast_frame, b"pos", self)
        pos_anim.setDuration(150)
        pos_anim.setEasingCurve(QEasingCurve.InCubic)
        pos_anim.setStartValue(cur)
        pos_anim.setEndValue(up)
        op_anim = QPropertyAnimation(self._toast_effect, b"opacity", self)
        op_anim.setDuration(140)
        op_anim.setEasingCurve(QEasingCurve.InCubic)
        op_anim.setStartValue(self._toast_effect.opacity())
        op_anim.setEndValue(0.0)
        self._toast_pos_anim = pos_anim
        self._toast_op_anim = op_anim

        def finish() -> None:
            try:
                self.toast_frame.hide()
                self._toast_effect.setOpacity(1.0)
            except Exception:
                pass
            if self._toast_op_anim is op_anim:
                self._toast_op_anim = None
            if self._toast_pos_anim is pos_anim:
                self._toast_pos_anim = None

        op_anim.finished.connect(finish)
        pos_anim.start()
        op_anim.start()

    def _position_toast(self) -> None:
        if not hasattr(self, "toast_frame") or not getattr(self, "_toast_text", ""):
            return
        self._layout_toast()
        target = self._toast_target_pos()
        if self._toast_pos_anim is not None:
            self._toast_pos_anim.setEndValue(target)
            return
        self.toast_frame.move(target)

    def _tick_clock(self) -> None:
        if self.is_mini:
            self.mini.refresh_clock()
        now = datetime.now()
        if self._last_today is None or getattr(self._last_today, "date", None) != now.date():
            self.refresh_today()

    def _grab_to(self, path: str) -> None:
        try:
            self.grab().save(path)
        except Exception:
            pass
        QApplication.quit()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.grip.move(self.width() - 22, self.height() - 22)
        if hasattr(self, "topbar"):
            self.topbar.setGeometry(0, 0, self.width(), TOPBAR_H)
            if not self.is_mini and not self._ghost_active:
                self.topbar.raise_()
        if getattr(self, "_settings_open", False):
            self.hide_settings_panel()
        self._layout_handles()
        self._position_toast()
        if hasattr(self, "settings_panel") and self.settings_panel.isVisible():
            self._position_settings_panel()
            self.settings_panel.raise_()
        if hasattr(self, "toast_frame") and self.toast_frame.isVisible():
            self.toast_frame.raise_()
        if not self._ghost_active and self._morph_from is None and self._resize_dir is None:
            self.notify_glass()

    def _paint_ghost(self, p: QPainter) -> None:
        pal = P()
        w, h = self.width(), self.height()
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, 22, 22)
        p.setClipPath(path)
        p.drawImage(0, 0, self._window_bg_image(self.width(), self.height()))
        # 轻量玻璃幽灵：缩放/拖拽时只画标志，不重排界面
        compact = self._ghost_compact or w < 330 or h < 380
        if compact:
            mark = 40 if min(w, h) < 150 else 46
            lp = logo_pixmap(mark)
            p.drawPixmap(int((w - mark) / 2), int((h - mark) / 2), lp)
        else:
            mark = 58
            lp = logo_pixmap(mark)
            name = "壁纸日历"
            fnt = font(15, bold=True)
            fm = QFontMetrics(fnt)
            tw = fm.horizontalAdvance(name)
            total = mark + 12 + tw
            x0 = int((w - total) / 2)
            y0 = int((h - mark) / 2)
            p.drawPixmap(x0, y0, lp)
            p.setFont(fnt)
            p.setPen(QColor(pal["text"]))
            p.drawText(QRectF(x0 + mark + 12, 0, tw + 8, h), Qt.AlignVCenter | Qt.AlignLeft, name)
        p.setClipping(False)
        pen = QPen(pal["border"])
        pen.setWidthF(1.1)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        if self._ghost_active:
            self._paint_ghost(p)
            return
        # 缩放动画期间：只绘制缓存的界面快照，不重排/重绘子控件，保证 60fps 顺滑
        if self._morph_from is not None or self._morph_to is not None:
            p.setRenderHint(QPainter.SmoothPixmapTransform, True)
            eased = max(0.0, min(1.0, self._morph_t))
            radius = 20.0 + 2.0 * eased if self._morph_expanding else 22.0 - 2.0 * eased
            path = QPainterPath()
            path.addRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
            p.setClipPath(path)
            area = QRectF(0, 0, self.width(), self.height())
            lin = max(0.0, min(1.0, self._morph_lin))

            def _ss(x: float, a: float, b: float) -> float:
                t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
                return t * t * (3.0 - 2.0 * t)

            # 清晰快照的液态形变：等比缩放 + 圆角裁切 + 短交叉淡化，全程不糊成重影
            if self._morph_expanding:
                # 放大：主界面快照始终清晰垫底，缩小版只在最开始极短地淡出
                self._draw_morph_cover(p, self._morph_to, area, self._morph_to_size, 1.0)
                from_a = 1.0 - _ss(lin, 0.0, 0.16)
                if from_a > 0.004:
                    self._draw_morph_cover(p, self._morph_from, area, self._morph_from_size, from_a)
            else:
                # 缩小：先让主界面快照清晰等比缩小，尺寸基本到位后再快速切到缩小版
                self._draw_morph_cover(p, self._morph_from, area, self._morph_from_size, 1.0)
                to_a = _ss(lin, 0.80, 0.995)
                if to_a > 0.004:
                    self._draw_morph_cover(p, self._morph_to, area, self._morph_to_size, to_a)
            p.setClipping(False)
            pen = QPen(P()["border"])
            pen.setWidthF(1.1)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            return

        pal = P()
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = 22 if not self.is_mini else 20
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)
        p.setClipPath(path)
        p.drawImage(0, 0, self._window_bg_image(self.width(), self.height()))
        p.setClipping(False)
        pen = QPen(pal["border"])
        pen.setWidthF(1.1)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

    # ---------- file drag/drop ----------
    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile():
                    ext = Path(url.toLocalFile()).suffix.lower()
                    if ext in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".avif", ".mp4", ".webm", ".mov", ".m4v", ".ogv", ".avi"}:
                        event.acceptProposedAction()
                        return
        event.ignore()

    def dropEvent(self, event) -> None:
        paths = [Path(u.toLocalFile()) for u in event.mimeData().urls() if u.isLocalFile()]
        if paths:
            self.upload_paths(paths)
            event.acceptProposedAction()
        else:
            event.ignore()

    def closeEvent(self, event) -> None:
        self.save_state()
        if self.tray.isVisible():
            self.tray.hide()
        event.accept()
        QApplication.quit()


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    screenshot = None
    mini = "--mini" in argv
    if "--screenshot" in argv:
        i = argv.index("--screenshot")
        if i + 1 < len(argv):
            screenshot = argv[i + 1]
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("WallpaperCalendar")
    app.setWindowIcon(app_icon())
    app.setFont(font(12))
    base = resource_root()
    win = MainWindow(base, screenshot_arg=screenshot, mini_arg=mini)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())