"""演示页共用的应用外壳：统一顶栏、液态玻璃精修样式、10 次缩放彩蛋与跨视图控制。

这里的字符串会被注入到 docs/library-demo.html、docs/calendar-demo.html、
docs/preview-2027.html 三个单文件页面里；所有交互只用原生 CSS / JS，
不引入任何外部依赖，也不产生水印。
"""

from __future__ import annotations

APP_ICON_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<rect x="3.5" y="5" width="17" height="15.5" rx="4"></rect>'
    '<path d="M8 3.2v3.6M16 3.2v3.6M3.5 10h17"></path>'
    '<path d="M8 14h2.2M13.8 14H16M8 17h2.2" stroke-width="1.7"></path>'
    "</svg>"
)

MIN_INWARD_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M20 4L13.2 10.8M13.2 6.8V10.8h4"></path>'
    '<path d="M4 20L10.8 13.2M10.8 17.2V13.2h-4"></path>'
    "</svg>"
)

EXPAND_OUTWARD_SVG = (
    '<svg class="wc-expand-glyph" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M10.8 13.2L20 4M15.8 4H20v4.2"></path>'
    '<path d="M13.2 10.8L4 20M8.2 20H4v-4.2"></path>'
    "</svg>"
)

SUN_SVG = (
    '<svg class="wc-ic-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="4.1"></circle>'
    '<path d="M12 2.8v2.1M12 19.1v2.1M2.8 12h2.1M19.1 12h2.1M5.5 5.5l1.5 1.5M17 17l1.5 1.5M18.5 5.5L17 7M7 17l-1.5 1.5"></path>'
    '</svg>'
)
MOON_SVG = (
    '<svg class="wc-ic-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M20.4 14.6A8.6 8.6 0 0 1 9.4 3.6a8.6 8.6 0 1 0 11 11Z"></path>'
    '</svg>'
)

CLOSE_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" '
    'stroke-linecap="round" aria-hidden="true">'
    '<path d="M6.4 6.4L17.6 17.6M17.6 6.4L6.4 17.6"></path>'
    '</svg>'
)

NAV_ITEMS = (
    ("library", "library-demo.html", "壁纸库"),
    ("calendar", "calendar-demo.html", "日历排期"),
    ("preview", "preview-2027.html", "年度日历"),
)


def topbar_html(view: str) -> str:
    links = []
    for key, href, label in NAV_ITEMS:
        active = " active" if key == view else ""
        current = ' aria-current="page"' if key == view else ""
        links.append(
            f'<a href="{href}" data-view="{key}" class="wc-tab{active}"{current}>{label}</a>'
        )
    return f"""<header class="wc-topbar" aria-label="壁纸日历应用栏">
  <button class="wc-app-btn" id="wc-min-btn" type="button" title="缩小到伴随面板" aria-label="缩小到伴随面板">
    <span class="wc-app-glyph">{APP_ICON_SVG}</span>
    <span class="wc-min-glyph">{MIN_INWARD_SVG}</span>
  </button>
  <div class="wc-brand"><strong>壁纸日历</strong><span>Wallpaper Calendar</span></div>
  <nav class="wc-tabs" aria-label="主导航">{''.join(links)}</nav>
  <div class="wc-top-right">
    <span class="wc-status" id="wc-we-status"><i></i><b>Wallpaper Engine 已连接</b></span>
    <button class="wc-theme-btn" id="wc-theme-btn" type="button" title="切换到浅色模式" aria-label="切换深浅色模式">
      <span class="wc-theme-ic">{SUN_SVG}</span>
      <span class="wc-theme-ic">{MOON_SVG}</span>
    </button>
    <button class="wc-win-close" id="wc-win-close" type="button" title="关闭壁纸日历" aria-label="关闭壁纸日历">{CLOSE_SVG}</button>
  </div>
</header>"""


EGG_HTML = """<div class="wc-egg" id="wc-egg" hidden>
  <div class="wc-egg-card" role="dialog" aria-modal="true" aria-labelledby="wc-egg-title">
    <div class="wc-egg-icon" aria-hidden="true">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="12" cy="12" r="8.4"></circle>
        <path d="M8.4 9.4l1.9 1.1M15.6 9.4l-1.9 1.1M8.6 15.2c1 1.2 2.1 1.8 3.4 1.8s2.4-.6 3.4-1.8"></path>
        <path d="M12 3.2l.7 1.7 1.8.1-1.4 1.1.5 1.7-1.6-1-1.6 1 .5-1.7-1.4-1.1 1.8-.1z" fill="currentColor" stroke="none"></path>
      </svg>
    </div>
    <strong id="wc-egg-title">要...坏掉惹</strong>
    <p class="wc-egg-face">(*&gt;﹏&lt;*)′</p>
    <p class="wc-egg-sub">一分钟内放大缩小 10 次啦，让我缓一缓嘛。</p>
    <button class="wc-egg-btn" id="wc-egg-ok" type="button">好啦好啦</button>
  </div>
</div>"""

GAME_ICON_SVG = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M6.5 8h11a4 4 0 0 1 3.86 5.05l-.62 3.1a2.2 2.2 0 0 1-3.8 1.02L15.3 15H8.7l-1.64 2.17a2.2 2.2 0 0 1-3.8-1.02l-.62-3.1A4 4 0 0 1 6.5 8Z"/>'
    '<path d="M7.5 11.2v3M6 12.7h3"/>'
    '<circle cx="16" cy="11.8" r=".7" fill="currentColor" stroke="none"/>'
    '<circle cx="18" cy="13.6" r=".7" fill="currentColor" stroke="none"/>'
    '</svg>'
)

GLASS_SVG = """<svg class="wc-glass-defs" width="0" height="0" aria-hidden="true" focusable="false">
  <defs>
    <filter id="wc-liquid-edge" x="-2%" y="-80%" width="104%" height="260%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.012 0.02" numOctaves="1" seed="7" result="noise"/>
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="16" xChannelSelector="R" yChannelSelector="G"/>
    </filter>
  </defs>
</svg>"""

MINI_VIEW_HTML = f"""<div class="wc-mini-view" id="wc-mini-view" aria-label="壁纸日历伴随面板">
  <div class="wc-mini-head">
    <button class="wc-mini-logo" id="mini-expand" type="button" title="放大到壁纸日历主窗口" aria-label="放大到壁纸日历主窗口">
      <span class="wc-mini-logo-date"><em>12月</em><b>25</b></span>
      <span class="wc-mini-expand-glyph">{EXPAND_OUTWARD_SVG}</span>
    </button>
    <div class="wc-mini-title">
      <strong>壁纸日历</strong>
      <span class="wc-mini-dock" id="mini-dock"><i></i><b id="mini-dock-text">已贴合 WE</b></span>
    </div>
    <button class="wc-mini-theme" id="mini-theme-btn" type="button" title="切换到浅色模式" aria-label="切换深浅色模式">
      <span class="wc-theme-ic">{SUN_SVG}</span>
      <span class="wc-theme-ic">{MOON_SVG}</span>
    </button>
    <button class="wc-mini-close" id="mini-close-btn" type="button" title="关闭壁纸日历" aria-label="关闭壁纸日历">{CLOSE_SVG}</button>
  </div>
  <div class="wc-mini-date">
    <div><strong>12月25日</strong><span>周五 · 农历冬月廿八</span></div>
    <span class="wc-mini-tag">圣诞节</span>
  </div>
  <div class="wc-mini-preview">
    <div class="wc-mini-art" aria-hidden="true"></div>
    <div><strong>雪夜圣诞</strong><span>christmas · 3 张</span></div>
  </div>
  <div class="wc-mini-next">
    <span>下次更换</span><strong>12月27日 00:00</strong><em>2 天后</em>
  </div>
  <button class="wc-mini-game" id="mini-game-btn" type="button">
    <span class="wc-mini-game-icon" aria-hidden="true">{GAME_ICON_SVG}</span>
    <span><strong>游戏模式</strong><small>收起面板 · 暂停渲染 · 停止轮询</small></span>
  </button>
  <div class="wc-mini-foot">拖边缘放大即脱离 · 缩小自动贴合</div>
</div>
<div class="wc-rz n" data-dir="n" aria-hidden="true"></div>
<div class="wc-rz s" data-dir="s" aria-hidden="true"></div>
<div class="wc-rz w" data-dir="w" aria-hidden="true"></div>
<div class="wc-rz e" data-dir="e" aria-hidden="true"></div>
<div class="wc-rz nw" data-dir="nw" aria-hidden="true"></div>
<div class="wc-rz ne" data-dir="ne" aria-hidden="true"></div>
<div class="wc-rz sw" data-dir="sw" aria-hidden="true"></div>
<div class="wc-rz se" data-dir="se" aria-hidden="true"></div>"""


APP_CSS = r"""
/* ============================================================
   Wallpaper Calendar · app shell + refined Liquid Glass (v4)
   统一圆角：外容器 24 / 卡片 20 / 内嵌预览 14 / 控件 12 / 胶囊 999
   ============================================================ */
:root {
  --wc-ink: #F5F8FF;
  --wc-muted: rgba(228, 238, 255, 0.62);
  --wc-faint: rgba(228, 238, 255, 0.42);
  --wc-rim: rgba(255, 255, 255, 0.11);
  --wc-rim-strong: rgba(255, 255, 255, 0.20);
  --wc-fill: rgba(255, 255, 255, 0.075);
  --wc-fill-soft: rgba(255, 255, 255, 0.045);
  --wc-blue: #0A84FF;
  --wc-blue-hi: #3AA7FF;
  --wc-cyan: #64D2FF;
  --r-xl: 24px;
  --r-lg: 20px;
  --r-md: 14px;
  --r-ctrl: 12px;
  --r-pill: 999px;
}
html { color-scheme: dark; }
body {
  min-height: 100vh;
  color: var(--wc-ink);
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "PingFang SC", "Noto Sans CJK SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif !important;
  background:
    radial-gradient(1200px 760px at 12% -12%, rgba(24, 96, 190, 0.36), transparent 64%),
    radial-gradient(960px 680px at 90% -4%, rgba(104, 62, 172, 0.25), transparent 66%),
    radial-gradient(1000px 760px at 78% 104%, rgba(16, 112, 128, 0.15), transparent 66%),
    linear-gradient(168deg, #070B14 0%, #080D18 52%, #050810 100%) !important;
  background-attachment: fixed !important;
  -webkit-font-smoothing: antialiased;
  overflow-x: hidden;
}
body::before { opacity: 0.10 !important; }
body::after { display: none !important; }
::selection { background: rgba(10, 132, 255, 0.38); color: #fff; }
:focus-visible { outline: 2px solid rgba(100, 210, 255, 0.72); outline-offset: 2px; }

/* ---------- 统一应用顶栏 ---------- */
.wc-topbar {
  position: relative;
  z-index: 60;
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 56px;
  margin: 0 0 24px;
  padding: 8px 12px 8px 9px;
  border-radius: var(--r-lg);
  background: linear-gradient(180deg, rgba(25, 35, 55, 0.60), rgba(11, 18, 32, 0.48));
  box-shadow:
    inset 0 0 0 0.5px rgba(255, 255, 255, 0.13),
    inset 0 1px 0 rgba(255, 255, 255, 0.13),
    0 16px 38px rgba(0, 0, 0, 0.26);
  backdrop-filter: blur(26px) saturate(165%);
  -webkit-backdrop-filter: blur(26px) saturate(165%);
  animation: wcBarIn 0.44s cubic-bezier(0.22, 0.85, 0.24, 1) both;
}
@keyframes wcBarIn {
  from { opacity: 0; transform: translateY(-8px) scale(0.985); }
  to { opacity: 1; transform: none; }
}
.wc-app-btn {
  position: relative;
  width: 38px;
  height: 38px;
  flex: 0 0 38px;
  padding: 0;
  border: 0;
  border-radius: 11px;
  display: grid;
  place-items: center;
  color: #fff;
  cursor: pointer;
  overflow: hidden;
  background: linear-gradient(180deg, #3AA7FF 0%, #0A7BFF 56%, #0063D6 100%);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.34),
    inset 0 0 0 0.5px rgba(255, 255, 255, 0.16),
    0 6px 16px rgba(10, 123, 255, 0.26);
  transition: transform 0.18s cubic-bezier(0.2, 0.9, 0.3, 1.25), filter 0.18s ease;
}
.wc-app-btn:hover, .wc-app-btn:focus-visible { transform: translateY(-1px) scale(1.045); filter: brightness(1.06); }
.wc-app-btn:active { transform: scale(0.93); }
.wc-app-glyph,
.wc-min-glyph {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  transition: opacity 0.15s ease, transform 0.24s cubic-bezier(0.2, 0.9, 0.3, 1.35);
}
.wc-app-glyph svg, .wc-min-glyph svg { width: 19px; height: 19px; display: block; }
.wc-min-glyph { opacity: 0; transform: scale(0.58); }
.wc-app-btn:hover .wc-app-glyph,
.wc-app-btn:focus-visible .wc-app-glyph { opacity: 0; transform: scale(0.68); }
.wc-app-btn:hover .wc-min-glyph,
.wc-app-btn:focus-visible .wc-min-glyph { opacity: 1; transform: scale(1); }
.wc-brand { display: flex; flex-direction: column; line-height: 1.15; padding-right: 4px; white-space: nowrap; }
.wc-brand strong { font-size: 13.5px; font-weight: 650; letter-spacing: -0.01em; color: #F4F8FF; }
.wc-brand span { margin-top: 2px; font-size: 9px; letter-spacing: 0.15em; color: rgba(222, 235, 255, 0.42); text-transform: uppercase; }
.wc-tabs {
  display: flex;
  align-items: center;
  gap: 2px;
  margin-left: 4px;
  padding: 3px;
  border-radius: 999px;
  background: rgba(4, 9, 18, 0.38);
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.07), inset 0 1px 2px rgba(0, 0, 0, 0.24);
}
.wc-tab {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  border-radius: 999px;
  color: rgba(230, 240, 255, 0.62);
  font-size: 12px;
  font-weight: 550;
  text-decoration: none;
  white-space: nowrap;
  transition: color 0.16s ease, background 0.16s ease, box-shadow 0.16s ease;
}
.wc-tab:hover { color: #F2F8FF; background: rgba(255, 255, 255, 0.055); }
.wc-tab.active {
  color: #F8FBFF;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.16), rgba(255, 255, 255, 0.07));
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.14), 0 4px 12px rgba(0, 0, 0, 0.18);
}
.wc-top-right { margin-left: auto; display: flex; align-items: center; gap: 8px; }
.wc-theme-btn,
.wc-mini-theme {
  position: relative;
  width: 34px; height: 34px; flex: 0 0 34px;
  padding: 0; border: 0; border-radius: 50%;
  display: grid; place-items: center; cursor: pointer;
  color: rgba(235, 244, 255, 0.82);
  background: rgba(255, 255, 255, 0.065);
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.12);
  transition: background 0.16s ease, transform 0.18s cubic-bezier(0.2, 0.9, 0.3, 1.25), color 0.16s ease;
}
.wc-mini-theme { width: 28px; height: 28px; flex: 0 0 28px; margin-left: auto; }
.wc-theme-btn:hover,
.wc-mini-theme:hover { background: rgba(255, 255, 255, 0.12); color: #fff; transform: translateY(-1px); }
.wc-theme-btn:active,
.wc-mini-theme:active { transform: scale(0.92); }
.wc-win-close,
.wc-mini-close {
  position: relative; width: 34px; height: 34px; flex: 0 0 34px;
  padding: 0; border: 0; border-radius: 50%;
  display: grid; place-items: center; cursor: pointer;
  color: rgba(235, 244, 255, 0.78);
  background: rgba(255, 255, 255, 0.065);
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.12);
  transition: background 0.16s ease, transform 0.18s cubic-bezier(0.2, 0.9, 0.3, 1.25), color 0.16s ease;
}
.wc-mini-close { width: 28px; height: 28px; flex: 0 0 28px; }
.wc-win-close svg { width: 15px; height: 15px; display: block; }
.wc-mini-close svg { width: 13px; height: 13px; display: block; }
.wc-win-close:hover,
.wc-mini-close:hover { background: rgba(255, 69, 58, 0.88); color: #fff; transform: translateY(-1px); box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.28), 0 6px 16px rgba(255, 59, 48, 0.28); }
.wc-win-close:active,
.wc-mini-close:active { transform: scale(0.92); }
.wc-theme-ic { position: absolute; inset: 0; display: grid; place-items: center; transition: opacity 0.18s ease, transform 0.24s cubic-bezier(0.2, 0.9, 0.3, 1.3); }
.wc-theme-ic svg { width: 16px; height: 16px; display: block; }
.wc-mini-theme .wc-theme-ic svg { width: 14px; height: 14px; }
.wc-theme-btn .wc-ic-sun, .wc-mini-theme .wc-ic-sun { opacity: 1; transform: scale(1) rotate(0); }
.wc-theme-btn .wc-ic-moon, .wc-mini-theme .wc-ic-moon { opacity: 0; transform: scale(0.6) rotate(-30deg); }
html[data-wc-theme="light"] .wc-theme-btn .wc-ic-sun,
html[data-wc-theme="light"] .wc-mini-theme .wc-ic-sun { opacity: 0; transform: scale(0.6) rotate(30deg); }
html[data-wc-theme="light"] .wc-theme-btn .wc-ic-moon,
html[data-wc-theme="light"] .wc-mini-theme .wc-ic-moon { opacity: 1; transform: scale(1) rotate(0); }
.wc-status {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 6px 11px;
  border-radius: var(--r-pill);
  font-size: 11px;
  color: rgba(232, 242, 255, 0.72);
  background: rgba(255, 255, 255, 0.055);
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.09);
  white-space: nowrap;
}
.wc-status b { font-weight: 550; }
.wc-status i { width: 6px; height: 6px; border-radius: 50%; background: #32D74B; box-shadow: 0 0 8px rgba(50, 215, 75, 0.6); }
.wc-status.offline i { background: #FF9F0A; box-shadow: 0 0 8px rgba(255, 159, 10, 0.55); }

/* ---------- 通用玻璃卡片与按钮 ---------- */
.btn,
.book-btn,
.ghost-btn {
  border: 0 !important;
  border-radius: var(--r-ctrl) !important;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.10), rgba(255, 255, 255, 0.055)) !important;
  color: #F2F7FF !important;
  font-weight: 550 !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.14), inset 0 1px 0 rgba(255, 255, 255, 0.12), 0 6px 16px rgba(0, 0, 0, 0.18) !important;
  backdrop-filter: blur(18px) saturate(150%) !important;
  -webkit-backdrop-filter: blur(18px) saturate(150%) !important;
  transition: transform 0.16s cubic-bezier(0.2, 0.9, 0.3, 1.2), background 0.16s ease, box-shadow 0.16s ease, filter 0.16s ease !important;
}
.btn:hover,
.book-btn:hover,
.ghost-btn:hover {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.15), rgba(255, 255, 255, 0.08)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.19), inset 0 1px 0 rgba(255, 255, 255, 0.16), 0 8px 20px rgba(0, 0, 0, 0.22) !important;
}
.btn:active, .book-btn:active, .ghost-btn:active { transform: scale(0.97); }
.btn.primary,
.btn.primary.playing,
.book-btn.primary {
  color: #fff !important;
  background: linear-gradient(180deg, #2F9BFF 0%, #0A7CFF 58%, #0068E0 100%) !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.30), inset 0 -1px 0 rgba(0, 48, 110, 0.32), 0 8px 20px rgba(10, 124, 255, 0.26) !important;
}
.btn.primary:hover,
.btn.primary.playing:hover,
.book-btn.primary:hover { filter: brightness(1.06); background: linear-gradient(180deg, #3EA5FF 0%, #1585FF 58%, #0A70E8 100%) !important; }
.btn.primary.playing { background: linear-gradient(180deg, #FFB84D, #FF9F0A) !important; color: #1B1000 !important; box-shadow: inset 0 1px 0 rgba(255,255,255,.35), 0 8px 20px rgba(255,159,10,.24) !important; }

/* ---------- 壁纸库主界面 ---------- */
body[data-view="library"] .page { max-width: 1240px; padding: 20px 28px 54px; }
body[data-view="library"] .top { margin-bottom: 16px; }
body[data-view="library"] .top h1 {
  margin: 6px 0 7px;
  font-size: clamp(27px, 3.3vw, 38px);
  font-weight: 700;
  letter-spacing: -0.035em;
  line-height: 1.1;
  color: #F7FAFF;
  text-shadow: none;
}
body[data-view="library"] .kicker { color: rgba(158, 213, 255, 0.60); font-size: 10px; letter-spacing: 0.20em; }
body[data-view="library"] .sub { max-width: 760px; color: var(--wc-muted); font-size: 13px; line-height: 1.72; }
body[data-view="library"] .sub code { color: #C6EBFF; background: rgba(255, 255, 255, 0.065); border: 0.5px solid rgba(255, 255, 255, 0.09); border-radius: 6px; padding: 1px 6px; }
body[data-view="library"] .btn { padding: 9px 16px; font-size: 12px; }

body[data-view="library"] .stats { gap: 12px; margin: 15px 0 12px; }
body[data-view="library"] .stat,
body[data-view="library"] .rule-strip,
body[data-view="library"] .card,
body[data-view="library"] .group.uncat,
body[data-view="library"] .scanning {
  border: 0 !important;
  border-radius: 24px !important;
  background: linear-gradient(160deg, rgba(255, 255, 255, 0.085), rgba(255, 255, 255, 0.035)) !important;
  box-shadow:
    inset 0 0 0 0.5px rgba(255, 255, 255, 0.12),
    inset 0 1px 0 rgba(255, 255, 255, 0.13),
    0 16px 38px rgba(0, 0, 0, 0.24) !important;
  backdrop-filter: blur(24px) saturate(150%) !important;
  -webkit-backdrop-filter: blur(24px) saturate(150%) !important;
}
body[data-view="library"] .stat { padding: 13px 17px 12px; }
body[data-view="library"] .stat .label { color: var(--wc-muted); font-size: 11px; }
body[data-view="library"] .stat .value { margin-top: 1px; font-size: 27px; font-weight: 700; letter-spacing: -0.03em; color: #F7FAFF; }
body[data-view="library"] .stat .value span { color: var(--wc-faint); font-size: 11px; }
body[data-view="library"] .stat.pending {
  background: linear-gradient(160deg, rgba(255, 190, 96, 0.11), rgba(255, 255, 255, 0.033)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 205, 130, 0.18), inset 0 1px 0 rgba(255, 255, 255, 0.10), 0 14px 34px rgba(0, 0, 0, 0.22) !important;
}
body[data-view="library"] .stat.pending .value { color: #FFD9A0; }
body[data-view="library"] .rule-strip { padding: 11px 15px; margin-bottom: 16px; color: rgba(228, 238, 255, 0.56); font-size: 11.5px; line-height: 1.8; }
body[data-view="library"] .rule-strip strong { color: #EDF5FF; font-weight: 600; }
body[data-view="library"] .rule-strip .kw { color: #BFE9FF; background: rgba(100, 210, 255, 0.09); box-shadow: inset 0 0 0 0.5px rgba(100, 210, 255, 0.14); border: 0; padding: 2px 7px; font-size: 10.5px; }

body[data-view="library"] .group { margin-top: 24px; }
body[data-view="library"] .group-head { gap: 8px; margin-bottom: 9px; }
body[data-view="library"] .group-head .dot { width: 8px; height: 8px; box-shadow: 0 0 10px color-mix(in srgb, currentColor 55%, transparent); }
body[data-view="library"] .group-head h2 { font-size: 15.5px; font-weight: 650; letter-spacing: -0.01em; color: #F2F7FF; }
body[data-view="library"] .group-head .count { color: rgba(232, 244, 255, 0.66); background: rgba(255, 255, 255, 0.06); border: 0; box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.08); padding: 2px 8px; font-size: 10.5px; }
body[data-view="library"] .group-head .desc { color: rgba(218, 234, 255, 0.46); font-size: 11px; }
body[data-view="library"] .cards { gap: 12px; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); }
body[data-view="library"] .card { overflow: hidden; transition: transform 0.2s cubic-bezier(0.2, 0.8, 0.2, 1), box-shadow 0.2s ease; }
body[data-view="library"] .card:hover {
  transform: translateY(-2px);
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.18), inset 0 1px 0 rgba(255, 255, 255, 0.17), 0 22px 48px rgba(0, 0, 0, 0.32) !important;
}
body[data-view="library"] .thumb { border-bottom: 0.5px solid rgba(255, 255, 255, 0.07); }
body[data-view="library"] .thumb::before {
  background:
    radial-gradient(circle at 76% 20%, rgba(255, 255, 255, 0.42) 0 3%, rgba(255, 255, 255, 0.12) 11%, transparent 31%),
    linear-gradient(118deg, transparent 43%, rgba(255, 255, 255, 0.11) 50%, transparent 57%),
    linear-gradient(180deg, rgba(255, 255, 255, 0.12) 0%, transparent 32%, rgba(4, 10, 20, 0.42) 100%);
}
body[data-view="library"] .thumb::after {
  background: radial-gradient(circle at 34% 28%, rgba(255, 255, 255, 0.42) 0%, rgba(255, 255, 255, 0.10) 34%, rgba(255, 255, 255, 0.025) 58%, transparent 70%);
  border: 0.5px solid rgba(255, 255, 255, 0.24);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.42), inset -12px -18px 30px rgba(0, 0, 0, 0.12), 0 10px 28px rgba(0, 0, 0, 0.18);
}
body[data-view="library"] .type-badge {
  color: rgba(244, 251, 255, 0.92);
  background: rgba(8, 14, 26, 0.46);
  border: 0;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.14);
  backdrop-filter: blur(14px) saturate(150%); -webkit-backdrop-filter: blur(14px) saturate(150%);
  font-size: 9.5px;
  padding: 2px 7px;
}
body[data-view="library"] .id-badge { color: rgba(255, 255, 255, 0.58); font-size: 9px; }
body[data-view="library"] .card-body { padding: 10px 12px 12px; gap: 5px; }
body[data-view="library"] .card-title { font-size: 12.5px; font-weight: 600; color: #F5F9FF; }
body[data-view="library"] .card-meta { font-size: 10px; color: rgba(216, 232, 255, 0.48); }
body[data-view="library"] .badge { padding: 2px 8px; font-size: 9.5px; font-weight: 600; border: 0 !important; }
body[data-view="library"] .badge.auto { color: #A4F0C7; background: rgba(48, 209, 88, 0.10); box-shadow: inset 0 0 0 0.5px rgba(48, 209, 88, 0.16); }
body[data-view="library"] .badge.manual { color: #FFDDA1; background: rgba(255, 190, 80, 0.11); box-shadow: inset 0 0 0 0.5px rgba(255, 200, 110, 0.16); }
body[data-view="library"] .link-btn { color: rgba(156, 220, 255, 0.78); border-bottom: 0.5px solid rgba(156, 220, 255, 0.28); font-size: 10.5px; padding-bottom: 1px; }
body[data-view="library"] .link-btn:hover { color: #EAF8FF; border-color: rgba(234, 248, 255, 0.7); }
body[data-view="library"] .assign { color: rgba(210, 228, 255, 0.52); font-size: 10px; }
body[data-view="library"] .assign select {
  height: 31px;
  border: 0 !important;
  border-radius: var(--r-ctrl) !important;
  padding: 0 9px;
  color: #F2F7FF;
  font-size: 11px;
  background-color: rgba(6, 12, 24, 0.58) !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.13), inset 0 1px 0 rgba(255, 255, 255, 0.08) !important;
  backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
}
body[data-view="library"] .assign select option { background: #0D1524; color: #F2F7FF; }
body[data-view="library"] .assign select:focus { outline: 2px solid rgba(100, 210, 255, 0.48); outline-offset: 2px; }

body[data-view="library"] .group.uncat {
  margin-top: 28px;
  padding: 18px;
  background:
    radial-gradient(120% 90% at 6% 0%, rgba(255, 205, 128, 0.10), transparent 46%),
    linear-gradient(160deg, rgba(255, 255, 255, 0.075), rgba(255, 255, 255, 0.032)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 205, 130, 0.15), inset 0 1px 0 rgba(255, 255, 255, 0.10), 0 18px 44px rgba(0, 0, 0, 0.24) !important;
}
body[data-view="library"] .group.uncat .group-head h2 { color: #FFE1B0; }
body[data-view="library"] .group.uncat .group-head .count { color: #FFD79B; background: rgba(255, 190, 90, 0.10); box-shadow: inset 0 0 0 0.5px rgba(255, 205, 130, 0.14); }
body[data-view="library"] .group.uncat .desc { color: rgba(255, 226, 180, 0.58); }
body[data-view="library"] .group.uncat .card { background: linear-gradient(160deg, rgba(255, 255, 255, 0.075), rgba(255, 255, 255, 0.032)) !important; }
body[data-view="library"] .empty-note { color: rgba(255, 232, 196, 0.62); background: rgba(255, 255, 255, 0.04); box-shadow: inset 0 0 0 0.5px rgba(255, 224, 170, 0.10); border: 0; border-radius: var(--r-md); }
body[data-view="library"] .scan-bar { background: rgba(255, 255, 255, 0.08); }
body[data-view="library"] .scan-bar i { background: linear-gradient(90deg, #7AD8FF, #0A84FF); box-shadow: none; }

body.wc-shell-body #toast.toast { bottom: 68px !important; }
body[data-view="library"] .toast,
body[data-view="calendar"] .toast {
  z-index: 400 !important;
  border: 0 !important;
  border-radius: var(--r-pill) !important;
  background: rgba(14, 22, 38, 0.86) !important;
  color: #F5F8FF !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.13), 0 18px 44px rgba(0, 0, 0, 0.42) !important;
  backdrop-filter: blur(26px) saturate(160%) !important;
  -webkit-backdrop-filter: blur(26px) saturate(160%) !important;
}

/* ---------- 日历排期页 ---------- */
body[data-view="calendar"] .page { max-width: 1280px; padding: 20px 28px 48px; }
body[data-view="calendar"] .top { margin-bottom: 18px; }
body[data-view="calendar"] .top h1 { font-size: clamp(27px, 3.2vw, 38px); letter-spacing: -0.035em; color: #F7FAFF; text-shadow: none; }
body[data-view="calendar"] .sub { color: var(--wc-muted); font-size: 13px; line-height: 1.72; }
body[data-view="calendar"] .pill {
  border: 0;
  border-radius: var(--r-pill);
  padding: 8px 13px;
  color: rgba(232, 242, 255, 0.74);
  font-size: 11px;
  background: rgba(255, 255, 255, 0.055);
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.09);
  backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);
}
body[data-view="calendar"] .card,
body[data-view="calendar"] .month,
body[data-view="calendar"] .modal,
body[data-view="calendar"] .msg-box,
body[data-view="calendar"] .scanning {
  border: 0 !important;
  border-radius: var(--r-lg) !important;
  background: linear-gradient(160deg, rgba(255, 255, 255, 0.085), rgba(255, 255, 255, 0.035)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.12), 0 18px 42px rgba(0, 0, 0, 0.24) !important;
  backdrop-filter: blur(24px) saturate(150%) !important;
  -webkit-backdrop-filter: blur(24px) saturate(150%) !important;
}
body[data-view="calendar"] .card::before { display: none !important; }
body[data-view="calendar"] .transport { margin-top: 14px; padding: 16px 18px; }
body[data-view="calendar"] .stage-grid { gap: 18px; }
body[data-view="calendar"] .side { gap: 14px; }
body[data-view="calendar"] .card-head h2 { font-size: 15.5px; font-weight: 650; color: #F4F8FF; }
body[data-view="calendar"] .btn { padding: 8px 14px; font-size: 12px; }
body[data-view="calendar"] .btn.primary.playing { background: linear-gradient(180deg, #FFB84D, #FF9F0A) !important; color: #1B1000 !important; }
body[data-view="calendar"] .date-big b { font-size: 23px; letter-spacing: -0.03em; color: #F7FAFF; }
body[data-view="calendar"] .date-big span { color: var(--wc-muted); }
body[data-view="calendar"] .speed, body[data-view="calendar"] .hint { color: var(--wc-faint); }
body[data-view="calendar"] .speed select,
body[data-view="calendar"] input[type="date"] {
  border: 0 !important;
  border-radius: var(--r-ctrl) !important;
  color: #F2F7FF;
  background-color: rgba(6, 12, 24, 0.55) !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.13) !important;
  color-scheme: dark;
}
body[data-view="calendar"] .speed select { padding: 6px 10px; }
body[data-view="calendar"] input[type="date"] { padding: 6px 10px; }
body[data-view="calendar"] .facts > div { border-bottom: 0.5px solid rgba(255, 255, 255, 0.07); }
body[data-view="calendar"] .facts dt { color: var(--wc-muted); }
body[data-view="calendar"] .facts dd { color: #EDF5FF; }
body[data-view="calendar"] .badge { border: 0 !important; box-shadow: inset 0 0 0 0.5px rgba(100, 210, 255, 0.18) !important; background: rgba(10, 132, 255, 0.12) !important; color: #BCE9FF !important; }
body[data-view="calendar"] .custom-mark { border-radius: var(--r-pill); background: rgba(255, 190, 80, 0.12) !important; color: #FFDDA1 !important; box-shadow: inset 0 0 0 0.5px rgba(255, 205, 130, 0.18); }
body[data-view="calendar"] .customize-btn { background: linear-gradient(180deg, #2F9BFF, #0A7CFF) !important; color: #fff !important; border-radius: var(--r-ctrl) !important; box-shadow: inset 0 1px 0 rgba(255,255,255,.28), 0 8px 20px rgba(10,124,255,.24) !important; }
body[data-view="calendar"] .customize-btn.is-custom { background: linear-gradient(180deg, #34D06A, #1DAF4E) !important; color: #04150A !important; }
body[data-view="calendar"] .msg-box { padding: 11px 12px; background: linear-gradient(160deg, rgba(10, 132, 255, 0.12), rgba(255, 255, 255, 0.03)) !important; box-shadow: inset 0 0 0 0.5px rgba(100, 210, 255, 0.14) !important; }
body[data-view="calendar"] .msg-box span { color: #9BD9FF; }
body[data-view="calendar"] .msg-box.empty { background: rgba(255, 255, 255, 0.04) !important; box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.07) !important; }
body[data-view="calendar"] .chip {
  border: 0;
  border-radius: var(--r-pill);
  background: rgba(255, 255, 255, 0.055);
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.09);
  color: rgba(232, 242, 255, 0.70);
  font-size: 11px;
  padding: 6px 11px;
}
body[data-view="calendar"] .chip:hover { background: rgba(255, 255, 255, 0.09); color: #fff; box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.14); }
body[data-view="calendar"] .chip.active { background: linear-gradient(180deg, #2F9BFF, #0A7CFF); color: #fff; box-shadow: inset 0 1px 0 rgba(255,255,255,.26), 0 6px 14px rgba(10,124,255,.22); }
body[data-view="calendar"] .stats-card { padding: 15px 12px; border-radius: var(--r-lg) !important; }
body[data-view="calendar"] .stats-card .stat { background: transparent !important; box-shadow: none !important; backdrop-filter: none !important; border-radius: 0 !important; padding: 0; }
body[data-view="calendar"] .stat + .stat { border-left: 0.5px solid rgba(255, 255, 255, 0.08); }
body[data-view="calendar"] .stat b { font-size: 28px; font-weight: 700; letter-spacing: -0.035em; color: #F7FAFF; }
body[data-view="calendar"] .stat span { color: var(--wc-muted); }
body[data-view="calendar"] .calendar-section { margin-top: 26px; padding-top: 20px; border-top: 0.5px solid rgba(255, 255, 255, 0.07); }
body[data-view="calendar"] .cal-head h2 { font-size: 23px; font-weight: 700; letter-spacing: -0.025em; color: #F7FAFF; }
body[data-view="calendar"] .cal-note { color: var(--wc-muted); }
body[data-view="calendar"] .legend li {
  border: 0;
  border-radius: var(--r-pill);
  padding: 4px 10px;
  color: rgba(238, 247, 255, 0.78);
  font-size: 11px;
  background: rgba(255, 255, 255, 0.05);
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
}
body[data-view="calendar"] .legend em { color: var(--wc-faint); }
body[data-view="calendar"] .month { padding: 12px 11px 11px; border-radius: var(--r-lg) !important; }
body[data-view="calendar"] .month-head h3 { font-size: 15.5px; font-weight: 650; letter-spacing: -0.01em; color: #F2F7FF; }
body[data-view="calendar"] .month-head small { color: rgba(210, 230, 255, 0.38); font-size: 8.5px; }
body[data-view="calendar"] .weekdays span { color: rgba(220, 235, 255, 0.40); }
body[data-view="calendar"] .day {
  border-radius: 9px !important;
  background: color-mix(in srgb, var(--dot) 30%, rgba(255, 255, 255, 0.035)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.06) !important;
  backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
}
body[data-view="calendar"] .day.empty { background: transparent !important; box-shadow: none !important; }
body[data-view="calendar"] .day:hover:not(.empty) { transform: translateY(-1px); filter: brightness(1.12); box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.18), 0 4px 12px rgba(0, 0, 0, 0.22) !important; }
body[data-view="calendar"] .day.special { box-shadow: inset 0 0 0 1.25px var(--dot) !important; }
body[data-view="calendar"] .day.sel { outline: 2px solid rgba(130, 220, 255, 0.9); outline-offset: 1px; box-shadow: 0 0 0 3px rgba(100, 210, 255, 0.16) !important; }

body[data-view="calendar"] .modal-backdrop { background: rgba(3, 6, 13, 0.58); backdrop-filter: blur(20px) saturate(130%); -webkit-backdrop-filter: blur(20px) saturate(130%); }
body[data-view="calendar"] .modal { border-radius: var(--r-xl) !important; }
body[data-view="calendar"] .modal-head h2 { color: #F7FAFF; }
body[data-view="calendar"] .modal-sub { color: var(--wc-muted); }
body[data-view="calendar"] .modal h3 { color: #F3F8FF; font-size: 15px; }
body[data-view="calendar"] .pack-row {
  border: 0;
  border-radius: var(--r-md);
  background: rgba(255, 255, 255, 0.035);
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.07);
}
body[data-view="calendar"] .pack-row.recommended { background: linear-gradient(160deg, rgba(10, 132, 255, 0.11), rgba(255, 255, 255, 0.03)); box-shadow: inset 0 0 0 0.5px rgba(100, 210, 255, 0.16); }
body[data-view="calendar"] .pack-name { color: #F3F8FF; font-weight: 600; }
body[data-view="calendar"] .pack-tags { color: var(--wc-muted); }
body[data-view="calendar"] .pack-badge { background: rgba(10, 132, 255, 0.14); color: #B9E8FF; border-radius: var(--r-pill); font-weight: 600; }
body[data-view="calendar"] .thumb { border-radius: 11px; box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.10); color: #fff; }
body[data-view="calendar"] .thumb::before { opacity: 1; background: radial-gradient(circle at 78% 16%, rgba(255,255,255,.32) 0 4%, transparent 27%), radial-gradient(circle at 86% 10%, var(--ta1) 0, transparent 48%), linear-gradient(135deg, var(--ts), var(--te)); }
body[data-view="calendar"] .thumb::after { display: block !important; background: linear-gradient(180deg, transparent 30%, rgba(4, 9, 18, 0.58) 100%); }
body[data-view="calendar"] .thumb span { position: relative; z-index: 2; }
body[data-view="calendar"] .thumb:hover { transform: translateY(-2px); box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.18), 0 10px 22px rgba(0,0,0,.28); }
body[data-view="calendar"] .thumb.selected { outline: 2px solid rgba(120, 218, 255, 0.92); outline-offset: 2px; box-shadow: 0 0 0 4px rgba(100, 210, 255, 0.16); }
body[data-view="calendar"] .modal-foot { border-top: 0.5px solid rgba(255, 255, 255, 0.08); }

/* ---------- 年度日历页 ---------- */
body[data-view="preview"] .page { max-width: 1240px; padding: 20px 38px 44px; }
body[data-view="preview"] .hero { border-bottom: 0.5px solid rgba(255, 255, 255, 0.07); padding-bottom: 24px; margin-bottom: 20px; }
body[data-view="preview"] .kicker { color: rgba(158, 213, 255, 0.60); font-size: 10px; letter-spacing: 0.22em; }
body[data-view="preview"] .hero h1 { font-size: clamp(56px, 7.5vw, 84px); letter-spacing: -0.055em; text-shadow: none; }
body[data-view="preview"] .hero h1 span { font-size: 24px; font-weight: 600; letter-spacing: 0.10em; color: rgba(230, 242, 255, 0.82); }
body[data-view="preview"] .lead { color: var(--wc-muted); font-size: 15px; letter-spacing: 0.03em; }
body[data-view="preview"] .stats { gap: 11px; }
body[data-view="preview"] .stat,
body[data-view="preview"] .month,
body[data-view="preview"] .highlights {
  border: 0 !important;
  border-radius: var(--r-lg) !important;
  background: linear-gradient(160deg, rgba(255, 255, 255, 0.082), rgba(255, 255, 255, 0.033)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.11), inset 0 1px 0 rgba(255, 255, 255, 0.12), 0 16px 38px rgba(0, 0, 0, 0.22) !important;
  backdrop-filter: blur(24px) saturate(150%) !important;
  -webkit-backdrop-filter: blur(24px) saturate(150%) !important;
}
body[data-view="preview"] .stat { min-width: 114px; padding: 14px 17px 13px; border-radius: var(--r-lg) !important; }
body[data-view="preview"] .stat b { font-size: 31px; font-weight: 700; letter-spacing: -0.04em; color: #F7FAFF; }
body[data-view="preview"] .stat span { color: var(--wc-muted); font-size: 11px; }
body[data-view="preview"] .legend { gap: 7px 8px; margin-bottom: 18px; }
body[data-view="preview"] .legend li {
  border: 0;
  border-radius: var(--r-pill);
  padding: 4px 10px;
  color: rgba(238, 247, 255, 0.78);
  font-size: 11px;
  background: rgba(255, 255, 255, 0.05);
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
}
body[data-view="preview"] .legend li i { width: 8px; height: 8px; box-shadow: none; }
body[data-view="preview"] .legend em { color: var(--wc-faint); }
body[data-view="preview"] .months { gap: 14px; }
body[data-view="preview"] .month { padding: 15px 13px 13px; }
body[data-view="preview"] .month-head h2 { font-size: 18px; font-weight: 650; color: #F2F7FF; }
body[data-view="preview"] .month-head small { color: rgba(210, 230, 255, 0.38); }
body[data-view="preview"] .weekdays span { color: rgba(220, 235, 255, 0.40); }
body[data-view="preview"] .day {
  border-radius: 8px;
  background: color-mix(in srgb, var(--dot) 30%, rgba(255, 255, 255, 0.035)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.06);
  backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
}
body[data-view="preview"] .day.empty { background: transparent !important; box-shadow: none; }
body[data-view="preview"] .day.special { box-shadow: inset 0 0 0 1.25px var(--dot) !important; }
body[data-view="preview"] .day .lunar { color: rgba(232, 242, 255, 0.48); }
body[data-view="preview"] .day .tag { background: color-mix(in srgb, var(--dot) 62%, #071221); box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.10); }
body[data-view="preview"] .highlights { margin-top: 26px; padding: 20px 22px; }
body[data-view="preview"] .highlights h2 { font-size: 19px; font-weight: 650; letter-spacing: -0.015em; color: #F4F8FF; }
body[data-view="preview"] .highlights li { border-bottom: 0.5px solid rgba(255, 255, 255, 0.06); color: rgba(240, 247, 255, 0.82); }
body[data-view="preview"] .highlights time { color: #93DEFF; }
body[data-view="preview"] .highlights span.msg { color: rgba(216, 232, 255, 0.50); }
body[data-view="preview"] footer { border-top: 0.5px solid rgba(255, 255, 255, 0.06); color: rgba(216, 232, 255, 0.38); }

/* ---------- 响应式 ---------- */
@media (max-width: 760px) {
  .wc-topbar { gap: 8px; padding: 7px 9px; margin-bottom: 18px; overflow: hidden; }
  .wc-brand { display: none; }
  .wc-tabs { margin-left: 0; overflow-x: auto; scrollbar-width: none; }
  .wc-tabs::-webkit-scrollbar { display: none; }
  .wc-tab { padding: 7px 11px; font-size: 11.5px; }
  .wc-status { display: none; }
  body[data-view="library"] .page,
  body[data-view="calendar"] .page,
  body[data-view="preview"] .page { padding: 14px 14px 36px; }
  body[data-view="library"] .group.uncat { padding: 13px; border-radius: var(--r-lg) !important; }
  body[data-view="calendar"] .month { border-radius: var(--r-md) !important; }
  body[data-view="preview"] .month { border-radius: var(--r-md) !important; }
  body[data-view="preview"] .hero h1 { font-size: 52px; }
}

/* ---------- 普通应用窗口 + 固定液态玻璃导航栏 + 横向大桌面 ---------- */
body.wc-shell-body { height: 100vh; overflow: hidden !important; }
/* 演示壳内默认关闭大面背景模糊，仅固定顶栏与底部折射带开启，兼顾质感与性能 */
body.wc-shell-body *, body.wc-shell-body *::before, body.wc-shell-body *::after {
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
}
html.wc-embedded *, html.wc-embedded *::before, html.wc-embedded *::after {
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
}

/* 27 寸 2K 屏约 1/4 面积：最大 1280×720，圆角统一 24px */
.wc-app-window {
  position: fixed;
  left: 50%;
  top: 50%;
  width: min(1280px, calc(100vw - 48px));
  height: min(720px, calc(100vh - 48px));
  transform: translate(-50%, -50%);
  border-radius: 24px;
  overflow: hidden;
  z-index: 100;
  background: #050810;
  box-shadow:
    inset 0 0 0 1px rgba(255, 255, 255, 0.12),
    inset 0 1px 0 rgba(255, 255, 255, 0.16),
    0 44px 110px rgba(0, 0, 0, 0.66),
    0 14px 36px rgba(0, 0, 0, 0.44);
  contain: layout style;
}
body.wc-window-away .wc-app-window { visibility: hidden; opacity: 0; }
body.wc-page-closed > *:not(#wc-standalone-off) { display: none !important; }
#wc-standalone-off {
  position: fixed; inset: 0; z-index: 9999; display: grid; place-items: center;
  background:
    radial-gradient(900px 600px at 20% 0%, rgba(30, 100, 200, 0.28), transparent 62%),
    radial-gradient(800px 600px at 85% 100%, rgba(30, 140, 160, 0.16), transparent 62%),
    #070b14;
  color: #f5f8ff; font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "PingFang SC", "Microsoft YaHei", sans-serif;
}
#wc-standalone-off button {
  border: 0; border-radius: 999px; padding: 10px 20px; cursor: pointer;
  color: #fff; font: 600 13px/1 inherit;
  background: linear-gradient(180deg, #3AA7FF, #0A7BFF);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.35), 0 10px 24px rgba(10, 123, 255, 0.34);
}
.wc-app-window.wc-closed { opacity: 0 !important; visibility: hidden !important; pointer-events: none !important; }
.wc-bar-fixed .wc-topbar { cursor: grab; }
.wc-topbar button,
.wc-topbar a { cursor: pointer; }
.wc-mini-head { cursor: grab; }
.wc-mini-head button { cursor: pointer; }
body.wc-window-dragging,
body.wc-window-dragging * { user-select: none !important; -webkit-user-select: none !important; }
body.wc-window-dragging .wc-topbar,
body.wc-window-dragging .wc-mini-head { cursor: grabbing !important; }
@keyframes wcDetachPop {
  0% { transform: scale(1); }
  40% { transform: scale(1.035); }
  100% { transform: scale(1); }
}
.wc-app-window.is-mini.wc-detach-pop { animation: wcDetachPop 0.26s cubic-bezier(0.22, 1, 0.36, 1); }
.wc-app-window.is-narrow .wc-bar-fixed .wc-topbar { padding: 0 20px; }
.wc-app-window.is-narrow .wc-status { display: none; }
.wc-app-window.is-narrow .wc-brand span { display: none; }
.wc-app-window.is-narrow .wc-brand strong { font-size: 12.5px; }

/* 顶部导航栏固定在窗口最上方，整条液态玻璃；下方内容从它后面滚过 */
.wc-bar-fixed {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 86px;
  z-index: 80;
  pointer-events: none;
}
.wc-bar-fixed .wc-topbar {
  position: relative;
  margin: 0;
  width: 100%;
  max-width: none;
  height: 86px;
  min-height: 86px;
  padding: 0 clamp(20px, 3.6vw, 46px);
  border-radius: 24px 24px 0 0;
  animation: none;
  pointer-events: auto;
  overflow: visible;
  background: linear-gradient(180deg, rgba(19, 30, 49, 0.56), rgba(9, 16, 29, 0.38));
  box-shadow:
    inset 0 0 0 0.5px rgba(255, 255, 255, 0.15),
    inset 0 1px 0 rgba(255, 255, 255, 0.20),
    0 8px 24px rgba(0, 0, 0, 0.14);
  backdrop-filter: blur(20px) saturate(170%) brightness(1.04) !important;
  -webkit-backdrop-filter: blur(20px) saturate(170%) brightness(1.04) !important;
}
/* 顶栏下缘不再追加任何横条 */
.wc-glass-edge { display: none !important; }
.wc-glass-edge {
  position: absolute;
  left: 0;
  right: 0;
  bottom: -13px;
  height: 26px;
  pointer-events: none;
  opacity: 0;
  transition: opacity 0.24s ease;
  background: linear-gradient(180deg, rgba(205, 232, 255, 0.07), rgba(170, 215, 255, 0.02) 42%, transparent 100%);
  backdrop-filter: blur(5.5px) saturate(155%) brightness(1.07) !important;
  -webkit-backdrop-filter: blur(5.5px) saturate(155%) brightness(1.07) !important;
  -webkit-mask-image: linear-gradient(180deg, rgba(0,0,0,0.86) 0%, rgba(0,0,0,0.5) 38%, rgba(0,0,0,0.16) 72%, transparent 100%);
  mask-image: linear-gradient(180deg, rgba(0,0,0,0.86) 0%, rgba(0,0,0,0.5) 38%, rgba(0,0,0,0.16) 72%, transparent 100%);
}
.wc-glass-edge::after {
  content: "";
  position: absolute; inset: 0;
  background:
    radial-gradient(55% 100% at 22% 0%, rgba(190, 232, 255, 0.12), transparent 72%),
    repeating-linear-gradient(100deg, rgba(255,255,255,0) 0 22px, rgba(255,255,255,0.07) 27px, rgba(255,255,255,0) 33px 56px);
  filter: blur(1.2px);
  mix-blend-mode: screen;
  opacity: 0.7;
  animation: wcCaustic 7s ease-in-out infinite alternate;
}
@keyframes wcCaustic {
  from { transform: translateX(-8px) skewX(-4deg); opacity: 0.72; }
  to { transform: translateX(9px) skewX(3deg); opacity: 1; }
}
.wc-app-window.is-scrolled .wc-glass-edge { opacity: 1; }
.wc-glass-defs { position: absolute; width: 0; height: 0; overflow: hidden; pointer-events: none; }
#wc-stage {
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  bottom: 0;
  z-index: 1;
  overflow: hidden;
}
.wc-world {
  position: absolute;
  left: 0;
  top: 0;
  width: 300%;
  height: 100%;
  display: flex;
  flex-wrap: nowrap;
  transform: translate3d(0, 0, 0);
  will-change: transform;
  backface-visibility: hidden;
  contain: layout style;
}
.wc-sheet {
  position: relative;
  flex: 0 0 33.333333%;
  width: 33.333333%;
  height: 100%;
  overflow: hidden;
  isolation: isolate;
  background:
    radial-gradient(1200px 760px at 12% -12%, rgba(24, 96, 190, 0.36), transparent 64%),
    radial-gradient(960px 680px at 90% -4%, rgba(104, 62, 172, 0.25), transparent 66%),
    radial-gradient(1000px 760px at 78% 104%, rgba(16, 112, 128, 0.15), transparent 66%),
    linear-gradient(168deg, #070B14 0%, #080D18 52%, #050810 100%);
  background-size: 100% 100%;
  background-repeat: no-repeat;
}
/* 壁纸库直接滚整张 sheet，让内容从固定玻璃顶栏后面经过 */
.wc-sheet[data-sheet="library"] { overflow-y: auto; overflow-x: hidden; overscroll-behavior: contain; }
.wc-sheet iframe { display: block; width: 100%; height: 100%; border: 0; background: #050810; }
.wc-sheet:not(.is-active) { pointer-events: none; }
.wc-sheet:not(.is-active) iframe,
.wc-sheet:not(.is-active) > .page { visibility: hidden; }
body.wc-panning .wc-sheet iframe,
body.wc-panning .wc-sheet > .page { visibility: visible !important; }
body.wc-panning .wc-sheet,
body.wc-panning .wc-sheet iframe { pointer-events: none; }
body.wc-resizing .wc-sheet,
body.wc-resizing .wc-sheet iframe { pointer-events: none !important; }
.wc-sheet .page { transition: none !important; will-change: auto !important; }
.wc-sheet[data-sheet="library"] > .page { padding-top: 110px !important; }

/* 内嵌的日历 / 年度日历页面隐藏自己的顶栏，内容从固定玻璃顶栏下方开始，可向上滚进顶栏后面 */
html.wc-embedded .wc-topbar { display: none !important; }
html.wc-embedded body .page { padding-top: 106px !important; }

/* ---------- 缩小态面板（与主窗口同一套深/浅色语言，只随主题切换） ---------- */
.wc-mini-view { display: none; }
.wc-app-window.is-mini {
  --mini-ink: #F4F8FF;
  --mini-muted: rgba(226, 238, 255, 0.60);
  --mini-faint: rgba(226, 238, 255, 0.42);
  --mini-card: rgba(255, 255, 255, 0.075);
  --mini-rim: rgba(255, 255, 255, 0.10);
  --mini-rim-soft: rgba(255, 255, 255, 0.07);
  --mini-chip: rgba(100, 210, 255, 0.14);
  --mini-chip-ink: #9BD9FF;
  --mini-ok: #8DE3B0;
  --mini-ok-bg: rgba(48, 209, 88, 0.13);
  --mini-game-ink: #F4F8FF;
  --mini-game-sub: rgba(224, 236, 255, 0.62);
  background:
    radial-gradient(120% 110% at 0% 0%, rgba(46, 125, 255, 0.22), transparent 55%),
    radial-gradient(90% 80% at 100% 100%, rgba(100, 210, 255, 0.10), transparent 60%),
    linear-gradient(158deg, rgba(20, 31, 52, 0.97), rgba(9, 15, 28, 0.98));
  box-shadow:
    inset 0 0 0 1px rgba(255, 255, 255, 0.13),
    inset 0 1px 0 rgba(255, 255, 255, 0.22),
    0 30px 78px rgba(0, 0, 0, 0.56),
    0 6px 18px rgba(0, 0, 0, 0.30);
  color: var(--mini-ink);
}
.wc-app-window.is-mini .wc-bar-fixed,
.wc-app-window.is-mini #wc-stage { display: none !important; }
.wc-app-window.is-mini .wc-mini-view {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 15px 16px 12px;
  gap: 10px;
  overflow: hidden;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif;
}
.wc-mini-head { display: flex; align-items: center; gap: 9px; flex: 0 0 auto; }
.wc-mini-logo {
  position: relative;
  width: 42px;
  height: 42px;
  flex: 0 0 42px;
  padding: 0;
  border: 0;
  border-radius: 13px;
  cursor: pointer;
  overflow: hidden;
  color: #fff;
  background: linear-gradient(180deg, #3FAEFF 0%, #0B7DFF 58%, #0064D8 100%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.42), 0 6px 14px rgba(10, 123, 255, 0.30);
  transition: transform 0.18s cubic-bezier(0.2, 0.9, 0.3, 1.25), filter 0.18s ease;
}
.wc-mini-logo:hover { transform: translateY(-1px) scale(1.04); filter: brightness(1.06); }
.wc-mini-logo:active { transform: scale(0.94); }
.wc-mini-logo-date {
  position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
  line-height: 1; font-weight: 700; letter-spacing: -0.02em; transition: opacity 0.15s ease, transform 0.22s cubic-bezier(0.2, 0.9, 0.3, 1.3);
}
.wc-mini-logo-date em { font-style: normal; font-size: 8px; font-weight: 600; opacity: 0.86; margin-bottom: 1px; }
.wc-mini-logo-date b { font-size: 15px; }
.wc-mini-logo .wc-mini-expand-glyph {
  position: absolute; inset: 0; display: grid; place-items: center; opacity: 0; transform: scale(0.6);
  transition: opacity 0.15s ease, transform 0.22s cubic-bezier(0.2, 0.9, 0.3, 1.35);
}
.wc-mini-logo .wc-mini-expand-glyph svg { width: 19px; height: 19px; display: block; }
.wc-mini-logo:hover .wc-mini-logo-date,
.wc-mini-logo:focus-visible .wc-mini-logo-date { opacity: 0; transform: scale(0.7); }
.wc-mini-logo:hover .wc-mini-expand-glyph,
.wc-mini-logo:focus-visible .wc-mini-expand-glyph { opacity: 1; transform: scale(1); }
.wc-mini-title { display: flex; flex-direction: column; line-height: 1.18; min-width: 0; }
.wc-mini-title strong { font-size: 13.5px; font-weight: 650; letter-spacing: -0.01em; color: var(--mini-ink); }
.wc-mini-dock { display: inline-flex; align-items: center; gap: 5px; margin-top: 3px; font-size: 10px; font-weight: 600; color: var(--mini-ok); white-space: nowrap; }
.wc-mini-dock i { width: 6px; height: 6px; border-radius: 50%; background: #30D158; box-shadow: 0 0 0 2px rgba(48, 209, 88, 0.16); }
.wc-mini-dock.offline { color: #FFC46B; }
.wc-mini-dock.offline i { background: #FF9F0A; box-shadow: 0 0 0 2px rgba(255, 159, 10, 0.18); }
.wc-mini-date { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; flex: 0 0 auto; }
.wc-mini-date > div { display: flex; flex-direction: column; line-height: 1.1; min-width: 0; }
.wc-mini-date strong { font-size: clamp(23px, 9vh, 30px); font-weight: 700; letter-spacing: -0.045em; color: var(--mini-ink); white-space: nowrap; }
.wc-mini-date span:not(.wc-mini-tag) { margin-top: 5px; font-size: 10.5px; color: var(--mini-muted); white-space: nowrap; }
.wc-mini-tag { flex: 0 0 auto; padding: 4px 9px; border-radius: 999px; font-size: 10px; font-weight: 650; color: var(--mini-chip-ink); background: var(--mini-chip); box-shadow: inset 0 0 0 0.5px rgba(100, 210, 255, 0.18); }
.wc-mini-preview {
  display: flex; align-items: center; gap: 10px; padding: 9px; border-radius: 16px; flex: 0 0 auto;
  background: var(--mini-card); box-shadow: inset 0 0 0 0.5px var(--mini-rim), 0 4px 12px rgba(0, 0, 0, 0.14);
}
.wc-mini-art {
  width: 66px; height: 46px; flex: 0 0 66px; border-radius: 10px;
  background:
    radial-gradient(circle at 72% 26%, rgba(255, 246, 214, 0.95) 0 9%, rgba(255, 246, 214, 0.18) 22%, transparent 42%),
    linear-gradient(180deg, #16345B 0%, #2F5D8C 58%, #DCE7F2 100%);
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.25);
}
.wc-mini-preview > div:last-child { display: flex; flex-direction: column; min-width: 0; }
.wc-mini-preview strong { font-size: 12px; font-weight: 650; color: var(--mini-ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.wc-mini-preview span { margin-top: 2px; font-size: 10px; color: var(--mini-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.wc-mini-next { display: flex; align-items: baseline; gap: 6px; padding: 0 2px; font-size: 10.5px; color: var(--mini-muted); white-space: nowrap; flex: 0 0 auto; }
.wc-mini-next strong { color: var(--mini-ink); font-weight: 650; }
.wc-mini-next em { margin-left: auto; font-style: normal; font-size: 9.5px; font-weight: 650; color: var(--mini-ok); background: var(--mini-ok-bg); padding: 2px 6px; border-radius: 999px; }
.wc-mini-game {
  width: 100%; display: flex; align-items: center; gap: 9px; padding: 8px 9px; margin-top: auto; flex: 0 0 auto;
  border: 0; border-radius: 13px; cursor: pointer; text-align: left; color: var(--mini-game-ink);
  background: linear-gradient(180deg, rgba(58, 122, 224, 0.78) 0%, rgba(17, 66, 148, 0.86) 100%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.24), inset 0 0 0 0.5px rgba(255, 255, 255, 0.12), 0 6px 14px rgba(3, 12, 30, 0.28);
  transition: filter 0.16s ease, transform 0.16s ease;
}
.wc-mini-game:hover { filter: brightness(1.1); }
.wc-mini-game:disabled { opacity: 0.5; cursor: default; filter: none; }
.wc-mini-game:active { transform: scale(0.985); }
.wc-mini-game-icon { width: 25px; height: 25px; flex: 0 0 25px; display: grid; place-items: center; border-radius: 8px; background: rgba(255, 255, 255, 0.13); }
.wc-mini-game strong { display: block; font-size: 11.5px; line-height: 1.25; font-weight: 650; }
.wc-mini-game small { display: block; margin-top: 1px; font-size: 9px; color: var(--mini-game-sub); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.wc-mini-foot { flex: 0 0 auto; text-align: center; font-size: 9px; letter-spacing: 0.01em; color: var(--mini-faint); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

html[data-wc-theme="light"] .wc-app-window.is-mini {
  --mini-ink: #132036;
  --mini-muted: rgba(38, 52, 76, 0.62);
  --mini-faint: rgba(38, 52, 76, 0.46);
  --mini-card: rgba(255, 255, 255, 0.60);
  --mini-rim: rgba(22, 38, 66, 0.10);
  --mini-rim-soft: rgba(22, 38, 66, 0.07);
  --mini-chip: rgba(10, 132, 255, 0.11);
  --mini-chip-ink: #1E5F9E;
  --mini-ok: #1B6E46;
  --mini-ok-bg: rgba(48, 180, 92, 0.12);
  --mini-game-ink: #F4F8FF;
  --mini-game-sub: rgba(224, 236, 255, 0.66);
  background: linear-gradient(158deg, rgba(244, 248, 255, 0.97), rgba(224, 233, 246, 0.96));
  box-shadow:
    inset 0 0 0 1px rgba(255, 255, 255, 0.72),
    inset 0 1px 0 rgba(255, 255, 255, 0.9),
    0 30px 78px rgba(0, 0, 0, 0.40),
    0 6px 18px rgba(0, 0, 0, 0.18);
  color: var(--mini-ink);
}
html[data-wc-theme="light"] .wc-mini-preview { box-shadow: inset 0 0 0 0.5px var(--mini-rim), 0 4px 12px rgba(20, 35, 60, 0.06); }
html[data-wc-theme="light"] .wc-mini-theme { color: rgba(36, 54, 82, 0.72); background: rgba(255, 255, 255, 0.55); box-shadow: inset 0 0 0 0.5px rgba(22, 38, 66, 0.10), inset 0 1px 0 rgba(255, 255, 255, 0.75); }
html[data-wc-theme="light"] .wc-mini-theme:hover { background: rgba(255, 255, 255, 0.86); color: #122036; }
html[data-wc-theme="light"] .wc-win-close,
html[data-wc-theme="light"] .wc-mini-close { color: rgba(36, 54, 82, 0.72); background: rgba(255, 255, 255, 0.55); box-shadow: inset 0 0 0 0.5px rgba(22, 38, 66, 0.10), inset 0 1px 0 rgba(255, 255, 255, 0.75); }
html[data-wc-theme="light"] .wc-win-close:hover,
html[data-wc-theme="light"] .wc-mini-close:hover { background: rgba(255, 69, 58, 0.9); color: #fff; }

/* 窗口八向缩放把手：拖动边缘即可在主窗口与缩小态之间直接切换 */
.wc-rz { position: absolute; z-index: 140; touch-action: none; }
.wc-rz.n { top: 0; left: 14px; right: 14px; height: 6px; cursor: ns-resize; }
.wc-rz.s { bottom: 0; left: 14px; right: 14px; height: 7px; cursor: ns-resize; }
.wc-rz.w { left: 0; top: 14px; bottom: 14px; width: 7px; cursor: ew-resize; }
.wc-rz.e { right: 0; top: 14px; bottom: 14px; width: 7px; cursor: ew-resize; }
.wc-rz.nw { top: 0; left: 0; width: 15px; height: 15px; cursor: nwse-resize; }
.wc-rz.ne { top: 0; right: 0; width: 15px; height: 15px; cursor: nesw-resize; }
.wc-rz.sw { bottom: 0; left: 0; width: 15px; height: 15px; cursor: nesw-resize; }
.wc-rz.se { bottom: 0; right: 0; width: 17px; height: 17px; cursor: nwse-resize; }
.wc-app-window.is-mini .wc-rz.se::after {
  content: ""; position: absolute; right: 5px; bottom: 5px; width: 9px; height: 9px;
  border-right: 1.5px solid rgba(36, 56, 86, 0.36); border-bottom: 1.5px solid rgba(36, 56, 86, 0.36);
  border-radius: 0 0 3px 0;
}
body.wc-resizing { user-select: none; }
body.wc-resizing .wc-app-window { cursor: default; }
.wc-app-window .wc-rz.se::after {
  content: ""; position: absolute; right: 5px; bottom: 5px; width: 9px; height: 9px;
  border-right: 1.5px solid rgba(210, 228, 255, 0.34); border-bottom: 1.5px solid rgba(210, 228, 255, 0.34);
  border-radius: 0 0 3px 0; pointer-events: none;
}
html[data-wc-theme="light"] .wc-app-window .wc-rz.se::after { border-color: rgba(36, 56, 86, 0.32); }

/* 缩放 / 拖拽时的液态玻璃幽灵层：只动这层轻量玻璃，真实界面在下面等落位后再显形 */
.wc-morph-ghost {
  position: fixed; left: 0; top: 0; width: 1000px; height: 620px; z-index: 200;
  transform-origin: 0 0;
  pointer-events: none; opacity: 0; visibility: hidden;
  border-radius: 24px; overflow: hidden;
  display: grid; place-items: center;
  background: #0C1628;
  border: 1px solid rgba(255, 255, 255, 0.17);
  transition: opacity 0.16s ease;
  will-change: transform, opacity;
}
.wc-morph-ghost.show { opacity: 1; visibility: visible; transition: none; }
.wc-morph-ghost.show.is-out { opacity: 0; transition: opacity 0.18s ease; }
.wc-ghost-inner { position: relative; display: flex; align-items: center; gap: 12px; }
.wc-morph-mark {
  position: relative; width: 58px; height: 58px; border-radius: 17px; display: grid; place-items: center; color: #fff;
  background: linear-gradient(180deg, #3AA7FF 0%, #0A7BFF 56%, #0063D6 100%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.38), 0 10px 26px rgba(10, 123, 255, 0.34);
}
.wc-morph-mark svg { width: 30px; height: 30px; display: block; }
.wc-ghost-name { font: 650 14px/1.2 -apple-system, BlinkMacSystemFont, "SF Pro Display", "PingFang SC", "Microsoft YaHei", sans-serif; letter-spacing: -0.01em; color: #F4F8FF; white-space: nowrap; }
.wc-morph-ghost.is-compact .wc-ghost-inner { gap: 0; }
.wc-morph-ghost.is-compact .wc-morph-mark { width: 44px; height: 44px; border-radius: 13px; }
.wc-morph-ghost.is-compact .wc-morph-mark svg { width: 22px; height: 22px; }
.wc-morph-ghost.is-compact .wc-ghost-name { display: none; }
.wc-app-window.wc-ghost-hidden { opacity: 0 !important; visibility: hidden !important; pointer-events: none !important; }
html[data-wc-theme="light"] .wc-morph-ghost {
  background: #EDF2FB;
  border-color: rgba(255, 255, 255, 0.92);
}
html[data-wc-theme="light"] .wc-ghost-name { color: #13213a; }

/* 游戏模式：缩小态暂时收起，桌面下层的游戏状态条接管 */
body.wc-mini-gaming .wc-app-window { opacity: 0; pointer-events: none; }

/* 内嵌子页独立加载时的轻量入场 */
@keyframes wcPageIn {
  from { opacity: 0; transform: translate3d(0, 10px, 0); }
  to { opacity: 1; transform: translate3d(0, 0, 0); }
}
body:not(.wc-shell-body).wc-entering .page {
  animation: wcPageIn 0.4s cubic-bezier(0.22, 1, 0.36, 1) both;
}

/* ---------- 桌面 / Wallpaper Engine 场景层（始终在主窗口后面，缩小时自然露出） ---------- */
.wc-frame-layer {
  position: fixed;
  inset: 0;
  z-index: 50;
  background: #050810;
  visibility: hidden;
  pointer-events: none;
  opacity: 0;
  overflow: hidden;
}
.wc-frame-layer.open { visibility: visible; pointer-events: auto; opacity: 1 !important; }
.wc-frame-layer iframe {
  display: block;
  width: 100%;
  height: 100%;
  border: 0;
  background: #050810;
}

/* ---------- 10 次缩放彩蛋对话框 ---------- */
.wc-egg {
  position: fixed;
  inset: 0;
  z-index: 9500;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgba(2, 5, 12, 0.48);
  backdrop-filter: blur(16px) saturate(120%);
  -webkit-backdrop-filter: blur(16px) saturate(120%);
}
.wc-egg[hidden] { display: none !important; }
.wc-egg-card {
  position: relative;
  width: min(330px, calc(100vw - 40px));
  padding: 24px 22px 20px;
  border-radius: var(--r-xl);
  text-align: center;
  color: var(--wc-ink);
  background:
    radial-gradient(120% 100% at 50% 0%, rgba(100, 210, 255, 0.16), transparent 54%),
    linear-gradient(162deg, rgba(34, 46, 72, 0.92), rgba(13, 21, 38, 0.92));
  box-shadow:
    inset 0 0 0 0.5px rgba(255, 255, 255, 0.16),
    inset 0 1px 0 rgba(255, 255, 255, 0.20),
    0 30px 80px rgba(0, 0, 0, 0.55);
  backdrop-filter: blur(30px) saturate(160%);
  -webkit-backdrop-filter: blur(30px) saturate(160%);
  animation: wcEggPop 0.62s cubic-bezier(0.22, 1.35, 0.36, 1) both;
}
@keyframes wcEggPop {
  0% { opacity: 0; transform: scale(0.72) rotate(-2deg); }
  55% { opacity: 1; transform: scale(1.045) rotate(1.2deg); }
  76% { transform: scale(0.985) rotate(-0.6deg); }
  100% { opacity: 1; transform: scale(1) rotate(0); }
}
.wc-egg-icon {
  width: 48px;
  height: 48px;
  margin: 0 auto 12px;
  display: grid;
  place-items: center;
  border-radius: 14px;
  color: #04101F;
  background: linear-gradient(160deg, #A6ECFF, #41B2FF 52%, #0A84FF);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.65), 0 8px 20px rgba(10, 132, 255, 0.32);
  animation: wcEggWiggle 1.1s ease-in-out 0.45s 2;
}
.wc-egg-icon svg { width: 26px; height: 26px; }
@keyframes wcEggWiggle {
  0%, 100% { transform: rotate(0); }
  25% { transform: rotate(-8deg) scale(1.04); }
  75% { transform: rotate(8deg) scale(1.04); }
}
.wc-egg-card strong { display: block; font-size: 20px; font-weight: 700; letter-spacing: -0.02em; color: #F8FBFF; }
.wc-egg-face { margin: 6px 0 0; font-size: 16px; font-weight: 600; letter-spacing: 0.04em; color: #9BE2FF; }
.wc-egg-sub { margin: 10px 0 16px; font-size: 12px; line-height: 1.6; color: rgba(228, 238, 255, 0.58); }
.wc-egg-btn {
  width: 100%;
  border: 0;
  border-radius: var(--r-ctrl);
  padding: 10px 16px;
  font-size: 13px;
  font-weight: 650;
  color: #fff;
  cursor: pointer;
  background: linear-gradient(180deg, #2F9BFF, #0A7CFF 58%, #0068E0);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.30), 0 8px 20px rgba(10, 124, 255, 0.26);
  transition: transform 0.16s cubic-bezier(0.2, 0.9, 0.3, 1.25), filter 0.16s ease;
}
.wc-egg-btn:hover { filter: brightness(1.07); transform: translateY(-1px); }
.wc-egg-btn:active { transform: scale(0.96); }

/* ---------- 浅色主题：主窗口 / 壁纸库 / 日历排期 / 年度日历 / 缩小态 共用同一套语言 ---------- */
html[data-wc-theme="light"] { color-scheme: light; }
html[data-wc-theme="light"] body.wc-shell-body { background: #dfe7f3; }
html[data-wc-theme="light"] body:not(.wc-shell-body) {
  background:
    radial-gradient(1000px 640px at 8% -8%, rgba(120, 180, 255, 0.34), transparent 62%),
    radial-gradient(880px 600px at 92% -4%, rgba(190, 155, 255, 0.24), transparent 64%),
    radial-gradient(760px 560px at 70% 92%, rgba(110, 215, 190, 0.18), transparent 64%),
    radial-gradient(720px 540px at 2% 82%, rgba(255, 188, 120, 0.16), transparent 64%),
    linear-gradient(165deg, #f6f9ff 0%, #eaf1fa 48%, #e2ebf6 100%) !important;
  color: #122036 !important;
}
html[data-wc-theme="light"] body:not(.wc-shell-body)::before { opacity: 0.06; }
html[data-wc-theme="light"] .wc-app-window {
  background: linear-gradient(160deg, #f7faff 0%, #e9eff8 100%);
  box-shadow:
    inset 0 0 0 1px rgba(255, 255, 255, 0.84),
    inset 0 1px 0 rgba(255, 255, 255, 0.96),
    0 42px 104px rgba(16, 38, 76, 0.28),
    0 10px 28px rgba(16, 38, 76, 0.16);
  color: #122036;
}
html[data-wc-theme="light"] .wc-bar-fixed .wc-topbar {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.80), rgba(235, 242, 252, 0.66));
  box-shadow:
    inset 0 0 0 0.5px rgba(255, 255, 255, 0.92),
    inset 0 1px 0 rgba(255, 255, 255, 0.98),
    0 8px 24px rgba(30, 55, 95, 0.08);
  backdrop-filter: blur(20px) saturate(170%) brightness(1.02) !important;
  -webkit-backdrop-filter: blur(20px) saturate(170%) brightness(1.02) !important;
}
html[data-wc-theme="light"] .wc-brand strong { color: #101b2e; }
html[data-wc-theme="light"] .wc-brand span { color: rgba(40, 58, 88, 0.48); }
html[data-wc-theme="light"] .wc-tabs { background: rgba(30, 50, 85, 0.06); box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.08), inset 0 1px 2px rgba(30, 50, 85, 0.07); }
html[data-wc-theme="light"] .wc-tab { color: rgba(35, 52, 80, 0.64); }
html[data-wc-theme="light"] .wc-tab:hover { color: #101b2e; background: rgba(255, 255, 255, 0.72); }
html[data-wc-theme="light"] .wc-tab.active { color: #101b2e; background: linear-gradient(180deg, #ffffff, rgba(255, 255, 255, 0.74)); box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.10), 0 4px 12px rgba(30, 55, 95, 0.10); }
html[data-wc-theme="light"] .wc-status { color: rgba(35, 52, 80, 0.74); background: rgba(255, 255, 255, 0.58); box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.10); }
html[data-wc-theme="light"] .wc-theme-btn { color: rgba(35, 52, 80, 0.76); background: rgba(255, 255, 255, 0.60); box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.10), inset 0 1px 0 rgba(255, 255, 255, 0.84); }
html[data-wc-theme="light"] .wc-theme-btn:hover { background: rgba(255, 255, 255, 0.9); color: #101b2e; }
html[data-wc-theme="light"] .wc-sheet {
  background:
    radial-gradient(1100px 700px at 10% -10%, rgba(120, 180, 255, 0.28), transparent 62%),
    radial-gradient(900px 650px at 92% -4%, rgba(190, 155, 255, 0.20), transparent 64%),
    radial-gradient(900px 700px at 78% 104%, rgba(120, 220, 215, 0.16), transparent 64%),
    linear-gradient(168deg, #f6f9ff 0%, #eaf1fa 52%, #e2ebf6 100%);
}
html[data-wc-theme="light"] .wc-sheet iframe { background: #eaf1fa; }
html[data-wc-theme="light"] .wc-glass-edge {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.34), rgba(210, 230, 255, 0.10) 46%, transparent 100%);
  backdrop-filter: blur(5.5px) saturate(140%) brightness(1.03) !important;
  -webkit-backdrop-filter: blur(5.5px) saturate(140%) brightness(1.03) !important;
}

/* 壁纸库 · 浅色 */
html[data-wc-theme="light"] body[data-view="library"] .kicker { color: rgba(36, 96, 164, 0.76); }
html[data-wc-theme="light"] body[data-view="library"] .top h1 { color: #101b2e; text-shadow: none; }
html[data-wc-theme="light"] body[data-view="library"] .sub { color: #4a5c78; }
html[data-wc-theme="light"] body[data-view="library"] .sub code { color: #1f5b96; background: rgba(10, 132, 255, 0.08); border-color: rgba(10, 132, 255, 0.14); }
html[data-wc-theme="light"] body[data-view="library"] .btn {
  color: #16243a !important;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.92), rgba(236, 243, 252, 0.76)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.14), inset 0 1px 0 rgba(255, 255, 255, 0.9), 0 6px 16px rgba(30, 55, 95, 0.10) !important;
}
html[data-wc-theme="light"] body[data-view="library"] .btn:hover { background: linear-gradient(180deg, #ffffff, rgba(246, 250, 255, 0.9)) !important; }
html[data-wc-theme="light"] body[data-view="library"] .btn.primary {
  color: #fff !important;
  background: linear-gradient(180deg, #3EA5FF 0%, #1585FF 58%, #0A70E8 100%) !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.34), 0 8px 20px rgba(10, 124, 255, 0.28) !important;
}
html[data-wc-theme="light"] body[data-view="library"] .stat,
html[data-wc-theme="light"] body[data-view="library"] .rule-strip,
html[data-wc-theme="light"] body[data-view="library"] .card,
html[data-wc-theme="light"] body[data-view="library"] .group.uncat,
html[data-wc-theme="light"] body[data-view="library"] .scanning {
  background: linear-gradient(160deg, rgba(255, 255, 255, 0.82), rgba(255, 255, 255, 0.56)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.9), inset 0 1px 0 rgba(255, 255, 255, 0.95), 0 14px 34px rgba(24, 52, 96, 0.10) !important;
}
html[data-wc-theme="light"] body[data-view="library"] .stat .label { color: #5a6b85; }
html[data-wc-theme="light"] body[data-view="library"] .stat .value { color: #13213a; }
html[data-wc-theme="light"] body[data-view="library"] .stat .value span { color: #7686a0; }
html[data-wc-theme="light"] body[data-view="library"] .stat.pending {
  background: linear-gradient(160deg, rgba(255, 226, 178, 0.72), rgba(255, 255, 255, 0.58)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(215, 160, 80, 0.24), inset 0 1px 0 rgba(255, 255, 255, 0.85), 0 12px 28px rgba(160, 110, 40, 0.10) !important;
}
html[data-wc-theme="light"] body[data-view="library"] .stat.pending .value { color: #9a5f16; }
html[data-wc-theme="light"] body[data-view="library"] .rule-strip { color: #52627a; }
html[data-wc-theme="light"] body[data-view="library"] .rule-strip strong { color: #182740; }
html[data-wc-theme="light"] body[data-view="library"] .rule-strip .kw { color: #165a92; background: rgba(10, 132, 255, 0.09); box-shadow: inset 0 0 0 0.5px rgba(10, 132, 255, 0.14); }
html[data-wc-theme="light"] body[data-view="library"] .group-head h2 { color: #16253e; }
html[data-wc-theme="light"] body[data-view="library"] .group-head .count { color: #4d5f79; background: rgba(30, 50, 85, 0.06); box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.08); }
html[data-wc-theme="light"] body[data-view="library"] .group-head .desc { color: #687892; }
html[data-wc-theme="light"] body[data-view="library"] .card:hover { box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.9), inset 0 1px 0 rgba(255, 255, 255, 0.95), 0 20px 42px rgba(24, 52, 96, 0.16) !important; }
html[data-wc-theme="light"] body[data-view="library"] .thumb { border-bottom-color: rgba(255, 255, 255, 0.32); }
html[data-wc-theme="light"] body[data-view="library"] .card-title { color: #15233b; }
html[data-wc-theme="light"] body[data-view="library"] .card-meta { color: #64748d; }
html[data-wc-theme="light"] body[data-view="library"] .badge.auto { color: #1d7a4e; background: rgba(48, 170, 95, 0.12); box-shadow: inset 0 0 0 0.5px rgba(48, 170, 95, 0.18); }
html[data-wc-theme="light"] body[data-view="library"] .badge.manual { color: #96611a; background: rgba(255, 180, 70, 0.14); box-shadow: inset 0 0 0 0.5px rgba(215, 150, 50, 0.20); }
html[data-wc-theme="light"] body[data-view="library"] .link-btn { color: #1a66a8; border-bottom-color: rgba(26, 102, 168, 0.34); }
html[data-wc-theme="light"] body[data-view="library"] .link-btn:hover { color: #0a4a84; }
html[data-wc-theme="light"] body[data-view="library"] .assign { color: #5c6d86; }
html[data-wc-theme="light"] body[data-view="library"] .assign select {
  color: #15233b; background-color: rgba(255, 255, 255, 0.86) !important;
  box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.16), inset 0 1px 0 rgba(255, 255, 255, 0.9) !important;
}
html[data-wc-theme="light"] body[data-view="library"] .assign select option { background: #ffffff; color: #15233b; }
html[data-wc-theme="light"] body[data-view="library"] .group.uncat {
  background: radial-gradient(120% 90% at 6% 0%, rgba(255, 205, 128, 0.28), transparent 48%), linear-gradient(160deg, rgba(255, 255, 255, 0.80), rgba(255, 250, 240, 0.56)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(215, 160, 80, 0.24), inset 0 1px 0 rgba(255, 255, 255, 0.92), 0 16px 38px rgba(120, 85, 30, 0.10) !important;
}
html[data-wc-theme="light"] body[data-view="library"] .group.uncat .group-head h2 { color: #7a4b12; }
html[data-wc-theme="light"] body[data-view="library"] .group.uncat .group-head .count { color: #82541c; background: rgba(255, 190, 90, 0.18); }
html[data-wc-theme="light"] body[data-view="library"] .group.uncat .desc { color: #7d5a2c; }
html[data-wc-theme="light"] body[data-view="library"] .group.uncat .card { background: linear-gradient(160deg, rgba(255, 255, 255, 0.86), rgba(255, 252, 245, 0.64)) !important; }
html[data-wc-theme="light"] body[data-view="library"] .empty-note { color: #7b5a2e; background: rgba(255, 255, 255, 0.55); box-shadow: inset 0 0 0 0.5px rgba(200, 150, 80, 0.16); }
html[data-wc-theme="light"] body[data-view="library"] .scan-bar { background: rgba(30, 50, 85, 0.08); }
html[data-wc-theme="light"] body[data-view="library"] .toast {
  background: rgba(255, 255, 255, 0.92) !important; color: #14233c !important;
  box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.12), 0 18px 44px rgba(20, 45, 85, 0.22) !important;
}

/* 日历排期 · 浅色 */
html[data-wc-theme="light"] body[data-view="calendar"] .top h1 { color: #101b2e; text-shadow: none; }
html[data-wc-theme="light"] body[data-view="calendar"] .sub { color: #4a5c78; }
html[data-wc-theme="light"] body[data-view="calendar"] .pill { color: #3b4e6b; background: rgba(255, 255, 255, 0.62); box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.10); }
html[data-wc-theme="light"] body[data-view="calendar"] .card,
html[data-wc-theme="light"] body[data-view="calendar"] .month,
html[data-wc-theme="light"] body[data-view="calendar"] .modal,
html[data-wc-theme="light"] body[data-view="calendar"] .msg-box,
html[data-wc-theme="light"] body[data-view="calendar"] .scanning {
  background: linear-gradient(160deg, rgba(255, 255, 255, 0.84), rgba(255, 255, 255, 0.58)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.9), inset 0 1px 0 rgba(255, 255, 255, 0.96), 0 16px 38px rgba(24, 52, 96, 0.10) !important;
}
html[data-wc-theme="light"] body[data-view="calendar"] .card-head h2 { color: #17263f; }
html[data-wc-theme="light"] body[data-view="calendar"] .date-big b { color: #13213a; }
html[data-wc-theme="light"] body[data-view="calendar"] .date-big span { color: #5a6b85; }
html[data-wc-theme="light"] body[data-view="calendar"] .speed,
html[data-wc-theme="light"] body[data-view="calendar"] .hint { color: #6a7a92; }
html[data-wc-theme="light"] body[data-view="calendar"] .speed select,
html[data-wc-theme="light"] body[data-view="calendar"] input[type="date"] {
  color: #15233b; background-color: rgba(255, 255, 255, 0.86) !important;
  box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.16) !important; color-scheme: light;
}
html[data-wc-theme="light"] body[data-view="calendar"] .facts > div { border-bottom-color: rgba(30, 50, 85, 0.08); }
html[data-wc-theme="light"] body[data-view="calendar"] .facts dt { color: #5a6b85; }
html[data-wc-theme="light"] body[data-view="calendar"] .facts dd { color: #17263f; }
html[data-wc-theme="light"] body[data-view="calendar"] .badge { background: rgba(10, 132, 255, 0.10) !important; color: #1a5c98 !important; box-shadow: inset 0 0 0 0.5px rgba(10, 132, 255, 0.16) !important; }
html[data-wc-theme="light"] body[data-view="calendar"] .custom-mark { background: rgba(255, 180, 60, 0.18) !important; color: #8a5510 !important; }
html[data-wc-theme="light"] body[data-view="calendar"] .msg-box span { color: #1a5f9e; }
html[data-wc-theme="light"] body[data-view="calendar"] .msg-box p { color: #23364f !important; }
html[data-wc-theme="light"] body[data-view="calendar"] .msg-box.empty { background: rgba(255, 255, 255, 0.55) !important; }
html[data-wc-theme="light"] body[data-view="calendar"] .taskbar {
  background: linear-gradient(180deg, rgba(18, 28, 46, 0.62), rgba(10, 18, 32, 0.56)) !important;
  border-color: rgba(255, 255, 255, 0.22) !important;
  color: rgba(245, 250, 255, 0.94) !important;
}
html[data-wc-theme="light"] body[data-view="calendar"] .tb-clock { color: rgba(244, 250, 255, 0.86); }
html[data-wc-theme="light"] body[data-view="calendar"] .chip { background: rgba(255, 255, 255, 0.64); box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.10); color: #415573; }
html[data-wc-theme="light"] body[data-view="calendar"] .chip:hover { background: #fff; color: #13213a; }
html[data-wc-theme="light"] body[data-view="calendar"] .stat + .stat { border-left-color: rgba(30, 50, 85, 0.08); }
html[data-wc-theme="light"] body[data-view="calendar"] .stat b { color: #13213a; }
html[data-wc-theme="light"] body[data-view="calendar"] .stat span { color: #5a6b85; }
html[data-wc-theme="light"] body[data-view="calendar"] .calendar-section { border-top-color: rgba(30, 50, 85, 0.08); }
html[data-wc-theme="light"] body[data-view="calendar"] .cal-head h2 { color: #13213a; }
html[data-wc-theme="light"] body[data-view="calendar"] .cal-note { color: #5a6b85; }
html[data-wc-theme="light"] body[data-view="calendar"] .legend li { background: rgba(255, 255, 255, 0.62); box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.08); color: #314666; }
html[data-wc-theme="light"] body[data-view="calendar"] .legend em { color: #6d7d95; }
html[data-wc-theme="light"] body[data-view="calendar"] .month-head h3 { color: #17263f; }
html[data-wc-theme="light"] body[data-view="calendar"] .month-head small { color: #71819a; }
html[data-wc-theme="light"] body[data-view="calendar"] .weekdays span { color: #6d7d95; }
html[data-wc-theme="light"] body[data-view="calendar"] .day {
  color: #17263f; background: color-mix(in srgb, var(--dot) 26%, rgba(255, 255, 255, 0.72)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.08) !important;
}
html[data-wc-theme="light"] body[data-view="calendar"] .day.special { box-shadow: inset 0 0 0 1.25px var(--dot) !important; }
html[data-wc-theme="light"] body[data-view="calendar"] .modal-backdrop { background: rgba(210, 222, 240, 0.62); }
html[data-wc-theme="light"] body[data-view="calendar"] .modal-head h2 { color: #13213a; }
html[data-wc-theme="light"] body[data-view="calendar"] .modal-sub,
html[data-wc-theme="light"] body[data-view="calendar"] .pack-tags { color: #5a6b85; }
html[data-wc-theme="light"] body[data-view="calendar"] .modal h3 { color: #17263f; }
html[data-wc-theme="light"] body[data-view="calendar"] .pack-row { background: rgba(255, 255, 255, 0.58); box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.08); }
html[data-wc-theme="light"] body[data-view="calendar"] .pack-row.recommended { background: linear-gradient(160deg, rgba(10, 132, 255, 0.10), rgba(255, 255, 255, 0.58)); box-shadow: inset 0 0 0 0.5px rgba(10, 132, 255, 0.18); }
html[data-wc-theme="light"] body[data-view="calendar"] .pack-name { color: #17263f; }
html[data-wc-theme="light"] body[data-view="calendar"] .pack-badge { background: rgba(10, 132, 255, 0.12); color: #1a5c98; }
html[data-wc-theme="light"] body[data-view="calendar"] .modal-foot { border-top-color: rgba(30, 50, 85, 0.08); }

/* 年度日历 · 浅色 */
html[data-wc-theme="light"] body[data-view="preview"] .hero { border-bottom-color: rgba(30, 50, 85, 0.08); }
html[data-wc-theme="light"] body[data-view="preview"] .kicker { color: rgba(36, 96, 164, 0.76); }
html[data-wc-theme="light"] body[data-view="preview"] .hero h1 { color: #101b2e; text-shadow: none; }
html[data-wc-theme="light"] body[data-view="preview"] .hero h1 span { color: #3f5371; }
html[data-wc-theme="light"] body[data-view="preview"] .lead { color: #4a5c78; }
html[data-wc-theme="light"] body[data-view="preview"] .stat,
html[data-wc-theme="light"] body[data-view="preview"] .month,
html[data-wc-theme="light"] body[data-view="preview"] .highlights {
  background: linear-gradient(160deg, rgba(255, 255, 255, 0.84), rgba(255, 255, 255, 0.58)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.9), inset 0 1px 0 rgba(255, 255, 255, 0.96), 0 16px 38px rgba(24, 52, 96, 0.10) !important;
}
html[data-wc-theme="light"] body[data-view="preview"] .stat b { color: #13213a; }
html[data-wc-theme="light"] body[data-view="preview"] .stat span { color: #5a6b85; }
html[data-wc-theme="light"] body[data-view="preview"] .legend li { background: rgba(255, 255, 255, 0.62); box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.08); color: #314666; }
html[data-wc-theme="light"] body[data-view="preview"] .legend em { color: #6d7d95; }
html[data-wc-theme="light"] body[data-view="preview"] .month-head h2 { color: #17263f; }
html[data-wc-theme="light"] body[data-view="preview"] .month-head small { color: #71819a; }
html[data-wc-theme="light"] body[data-view="preview"] .weekdays span { color: #6d7d95; }
html[data-wc-theme="light"] body[data-view="preview"] .day {
  background: color-mix(in srgb, var(--dot) 26%, rgba(255, 255, 255, 0.72)) !important;
  box-shadow: inset 0 0 0 0.5px rgba(30, 50, 85, 0.08);
}
html[data-wc-theme="light"] body[data-view="preview"] .day .lunar { color: #667690; }
html[data-wc-theme="light"] body[data-view="preview"] .day .tag { color: #fff; background: color-mix(in srgb, var(--dot) 62%, #23304a); box-shadow: inset 0 0 0 0.5px rgba(255, 255, 255, 0.16); }
html[data-wc-theme="light"] body[data-view="preview"] .highlights h2 { color: #16253e; }
html[data-wc-theme="light"] body[data-view="preview"] .highlights li { border-bottom-color: rgba(30, 50, 85, 0.07); color: #2d415f; }
html[data-wc-theme="light"] body[data-view="preview"] .highlights time { color: #1666a8; }
html[data-wc-theme="light"] body[data-view="preview"] .highlights b { color: #13213a; }
html[data-wc-theme="light"] body[data-view="preview"] .highlights span.msg { color: #62738c; }
html[data-wc-theme="light"] body[data-view="preview"] footer { border-top-color: rgba(30, 50, 85, 0.08); color: #6d7d95; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.001ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.001ms !important;
  }
}
"""


# 独立打开的 calendar / preview 页面负责：顶栏导航、最小化动画、彩蛋；
# 被 library 内嵌时只通过 postMessage 通知外层。
SHELL_CHILD_JS = r"""
(function () {
  var embedded = false;
  try { embedded = window.parent && window.parent !== window; } catch (err) { embedded = false; }
  var view = document.body.getAttribute('data-view') || '';
  var minBtn = document.getElementById('wc-min-btn');
  var tabs = document.querySelectorAll('.wc-tab');
  var page = document.querySelector('.page');
  var egg = document.getElementById('wc-egg');
  var eggOk = document.getElementById('wc-egg-ok');
  var status = document.getElementById('wc-we-status');
  var themeBtn = document.getElementById('wc-theme-btn');
  var closeBtn = document.getElementById('wc-win-close');
  var theme = 'dark';
  try { if (localStorage.getItem('wc_theme') === 'light') theme = 'light'; } catch (err) {}

  function paintTheme() {
    document.documentElement.setAttribute('data-wc-theme', theme);
    if (themeBtn) {
      var title = theme === 'light' ? '切换到深色模式' : '切换到浅色模式';
      themeBtn.setAttribute('title', title);
      themeBtn.setAttribute('aria-label', title);
    }
  }
  function setTheme(next, persist) {
    theme = next === 'light' ? 'light' : 'dark';
    paintTheme();
    if (persist) { try { localStorage.setItem('wc_theme', theme); } catch (err) {} }
  }
  paintTheme();
  if (closeBtn) {
    closeBtn.addEventListener('click', function () {
      if (embedded) {
        try { window.parent.postMessage({ type: 'wc-close-app' }, '*'); } catch (err) {}
        return;
      }
      if (document.body.classList.contains('wc-page-closed')) return;
      document.body.classList.add('wc-page-closed');
      var off = document.createElement('div');
      off.id = 'wc-standalone-off';
      off.innerHTML = '<div style="display:flex;flex-direction:column;align-items:center;gap:12px;text-align:center"><strong style="font-size:19px;font-weight:650">壁纸日历已关闭</strong><span style="font-size:12.5px;opacity:.62">点下面按钮可以重新打开</span><button type="button">重新打开</button></div>';
      document.body.appendChild(off);
      var btn = off.querySelector('button');
      if (btn) btn.addEventListener('click', function () {
        off.remove();
        document.body.classList.remove('wc-page-closed');
      });
    });
  }
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      var next = theme === 'light' ? 'dark' : 'light';
      if (embedded) {
        try { window.parent.postMessage({ type: 'wc-theme-toggle' }, '*'); } catch (err) {}
        setTheme(next, true);
      } else {
        setTheme(next, true);
      }
    });
  }

  function readWeState() {
    try { return sessionStorage.getItem('wc_we_open') !== '0'; } catch (err) { return true; }
  }
  function paintStatus() {
    if (!status) return;
    var open = readWeState();
    status.classList.toggle('offline', !open);
    var b = status.querySelector('b');
    if (b) b.textContent = open ? 'Wallpaper Engine 已连接' : 'Wallpaper Engine 未打开';
  }
  paintStatus();

  function showEgg() {
    if (!egg) return;
    egg.hidden = false;
    if (eggOk) eggOk.focus();
  }
  function hideEgg() { if (egg) egg.hidden = true; }
  if (eggOk) eggOk.addEventListener('click', hideEgg);
  if (egg) egg.addEventListener('click', function (e) { if (e.target === egg) hideEgg(); });

  if (embedded) {
    document.documentElement.classList.add('wc-embedded');
    for (var i = 0; i < tabs.length; i++) {
      (function (a) {
        a.addEventListener('click', function (e) {
          e.preventDefault();
          var target = a.getAttribute('data-view');
          if (target && target !== view) {
            try { window.parent.postMessage({ type: 'wc-nav', view: target }, '*'); } catch (err) {}
          }
        });
      })(tabs[i]);
    }
    if (minBtn) {
      minBtn.addEventListener('click', function () {
        try { window.parent.postMessage({ type: 'wc-minimize' }, '*'); } catch (err) {}
      });
    }
    window.addEventListener('message', function (e) {
      var d = e.data || {};
      if (d.type === 'wc-show-egg') showEgg();
      if (d.type === 'wc-we-state') paintStatus();
      if (d.type === 'wc-theme') setTheme(d.theme, false);
    });
    return;
  }

  // 独立打开时的最小化：整页轻量淡出 + 轻微上移，再进伴随面板
  if (minBtn) {
    minBtn.addEventListener('click', function () {
      if (document.body.classList.contains('wc-minimizing')) return;
      document.body.classList.add('wc-minimizing');
      var now = Date.now();
      var times = [];
      try { times = JSON.parse(sessionStorage.getItem('wc_toggle_times') || '[]'); if (!Array.isArray(times)) times = []; } catch (err) {}
      times = times.filter(function (t) { return typeof t === 'number' && now - t <= 60000; });
      times.push(now);
      if (times.length >= 10) { times = []; try { sessionStorage.setItem('wc_egg', '1'); } catch (err) {} }
      try { sessionStorage.setItem('wc_toggle_times', JSON.stringify(times)); } catch (err) {}
      var go = function () { location.href = 'companion-demo.html?min=1'; };
      if (page && page.animate) {
        var a = page.animate([
          { opacity: 1, transform: 'translate3d(0, 0, 0)' },
          { opacity: 0, transform: 'translate3d(0, -10px, 0)' }
        ], { duration: 230, easing: 'cubic-bezier(0.4, 0, 1, 1)', fill: 'both' });
        a.finished.then(go).catch(go);
        setTimeout(go, 300);
      } else {
        setTimeout(go, 220);
      }
    });
  }
  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    document.body.classList.remove('wc-minimizing');
    if (page && page.getAnimations) {
      try { page.getAnimations().forEach(function (a) { a.cancel(); }); } catch (err) {}
    }
  });
  if (new URLSearchParams(location.search).get('restore') === '1') {
    document.body.classList.add('wc-entering');
    setTimeout(function () { document.body.classList.remove('wc-entering'); }, 460);
  }
  try {
    if (sessionStorage.getItem('wc_egg') === '1') {
      sessionStorage.removeItem('wc_egg');
      setTimeout(showEgg, 480);
    }
  } catch (err) {}
})();
"""


# library 主文件使用：双 iframe 左右推入推出、缩进图标 / 从图标释放、连点彩蛋与状态同步。
LIBRARY_PARENT_JS = r"""
(function () {
  var appWindow = document.getElementById('wc-app-window');
  var world = document.getElementById('wc-world');
  var layer = document.getElementById('wc-frame-layer');
  var sheets = document.querySelectorAll('.wc-sheet');
  var miniView = document.getElementById('wc-mini-view');
  var egg = document.getElementById('wc-egg');
  var eggOk = document.getElementById('wc-egg-ok');
  var minBtn = document.getElementById('wc-min-btn');
  var miniExpand = document.getElementById('mini-expand');
  var miniGameBtn = document.getElementById('mini-game-btn');
  var miniDock = document.getElementById('mini-dock');
  var miniDockText = document.getElementById('mini-dock-text');
  var themeBtns = [document.getElementById('wc-theme-btn'), document.getElementById('mini-theme-btn')];
  var winCloseBtn = document.getElementById('wc-win-close');
  var miniCloseBtn = document.getElementById('mini-close-btn');
  var tabs = document.querySelectorAll('.wc-topbar .wc-tab');
  var status = document.getElementById('wc-we-status');
  var resizeHandles = document.querySelectorAll('.wc-rz');
  var frames = {
    calendar: document.getElementById('wc-frame-calendar'),
    preview: document.getElementById('wc-frame-preview'),
    companion: document.getElementById('wc-frame-companion')
  };
  if (!appWindow || !world || !layer || !sheets.length) return;

  var topbar = appWindow.querySelector('.wc-topbar');
  var ghost = document.getElementById('wc-morph-ghost');
  if (!ghost) {
    var glyphSrc = appWindow.querySelector('.wc-app-glyph');
    ghost = document.createElement('div');
    ghost.id = 'wc-morph-ghost';
    ghost.className = 'wc-morph-ghost';
    ghost.setAttribute('aria-hidden', 'true');
    ghost.innerHTML = '<div class="wc-ghost-inner"><div class="wc-morph-mark">' + (glyphSrc ? glyphSrc.innerHTML : '') +
      '</div><span class="wc-ghost-name">壁纸日历</span></div>';
    document.body.appendChild(ghost);
  }

  var INDEX = { library: 0, calendar: 1, preview: 2 };
  var PAN_MS = 410;
  var EASE_PAN = 'cubic-bezier(0.32, 0.72, 0, 1)';
  var MAIN_MAX_W = 1280;
  var MAIN_MAX_H = 720;
  var MAIN_MIN_W = 600;
  var MAIN_MIN_H = 420;
  var MINI_W = 244;
  var MINI_H = 340;
  var EGG_WINDOW = 60000;

  var current = 'library';
  var lastMain = 'library';
  var mode = 'main';
  var busy = false;
  var drag = null;
  var rect = { x: 0, y: 0, w: 0, h: 0 };
  var rectAnim = null;
  var toastTimer = null;
  var scrollRaf = 0;
  var docCache = {};
  var frameReady = { calendar: false, preview: false, companion: false };
  var loading = {};
  var mainCustom = false;
  var appClosed = false;
  var miniCustom = false;
  var miniAttached = true;
  var miniDrag = null;
  var windowDrag = null;
  var weOpen = true;
  var theme = 'dark';
  var toggleTimes = [];
  try { weOpen = sessionStorage.getItem('wc_we_open') !== '0'; } catch (err) {}
  try { if (localStorage.getItem('wc_theme') === 'light') theme = 'light'; } catch (err) {}
  try {
    var savedTimes = JSON.parse(sessionStorage.getItem('wc_toggle_times') || '[]');
    if (Array.isArray(savedTimes)) toggleTimes = savedTimes;
  } catch (err) {}

  // 桌面 + Wallpaper Engine 场景始终铺在主窗口后面；窗口缩小时自然露出，不做页面跳转
  layer.classList.add('open');
  layer.style.opacity = '1';
  layer.style.zIndex = '';
  layer.style.pointerEvents = 'auto';

  // ---------- 主题：主窗口 / 缩小态 / 内嵌页共用同一档位 ----------
  function syncThemeToFrame(kind) {
    var f = frames[kind];
    if (!f) return;
    try {
      if (f.contentDocument && f.contentDocument.documentElement) {
        f.contentDocument.documentElement.setAttribute('data-wc-theme', theme);
      }
    } catch (err) {}
    try { if (f.contentWindow) f.contentWindow.postMessage({ type: 'wc-theme', theme: theme }, '*'); } catch (err) {}
  }
  function paintThemeButtons() {
    var title = theme === 'light' ? '切换到深色模式' : '切换到浅色模式';
    for (var i = 0; i < themeBtns.length; i++) {
      if (!themeBtns[i]) continue;
      themeBtns[i].setAttribute('title', title);
      themeBtns[i].setAttribute('aria-label', title);
    }
  }
  function applyTheme(next, persist) {
    theme = next === 'light' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-wc-theme', theme);
    document.body.classList.toggle('wc-theme-light', theme === 'light');
    paintThemeButtons();
    syncThemeToFrame('calendar');
    syncThemeToFrame('preview');
    syncThemeToFrame('companion');
    if (persist) { try { localStorage.setItem('wc_theme', theme); } catch (err) {} }
  }
  function toggleTheme() { applyTheme(theme === 'light' ? 'dark' : 'light', true); }
  for (var tb = 0; tb < themeBtns.length; tb++) {
    if (themeBtns[tb]) themeBtns[tb].addEventListener('click', toggleTheme);
  }
  applyTheme(theme, false);

  function paintStatus() {
    if (status) {
      status.classList.toggle('offline', !weOpen);
      var b = status.querySelector('b');
      if (b) b.textContent = weOpen ? 'Wallpaper Engine 已连接' : 'Wallpaper Engine 未打开';
    }
    var miniOff = !weOpen || (mode === 'mini' && !miniAttached);
    if (miniDock) miniDock.classList.toggle('offline', miniOff);
    if (miniDockText) {
      miniDockText.textContent = !weOpen ? 'WE 未打开' : (mode === 'mini' && !miniAttached ? '已脱离 · 自由摆放' : '已贴合 WE');
    }
    if (miniGameBtn) miniGameBtn.disabled = !weOpen;
  }
  paintStatus();

  function paintTabs(view) {
    var activeView = view || current;
    for (var i = 0; i < tabs.length; i++) {
      var on = tabs[i].getAttribute('data-view') === activeView;
      tabs[i].classList.toggle('active', on);
      if (on) tabs[i].setAttribute('aria-current', 'page');
      else tabs[i].removeAttribute('aria-current');
    }
  }
  paintTabs('library');

  // 只有内容真的滚到顶栏后面时，才显示贴边折射；静止时没有多余横条
  function updateScrolled() {
    scrollRaf = 0;
    var scrolled = false;
    try {
      if (current === 'library') {
        var libSheet = document.querySelector('.wc-sheet[data-sheet="library"]');
        if (libSheet && libSheet.scrollTop > 4) scrolled = true;
      } else {
        var f = frames[current];
        var w = f && f.contentWindow;
        if (w && ((w.scrollY || 0) > 4 || (w.document && w.document.documentElement && w.document.documentElement.scrollTop > 4))) scrolled = true;
      }
    } catch (err) {}
    appWindow.classList.toggle('is-scrolled', scrolled);
  }
  function requestScrolled() { if (!scrollRaf) scrollRaf = requestAnimationFrame(updateScrolled); }
  var libScrollEl = document.querySelector('.wc-sheet[data-sheet="library"]');
  if (libScrollEl) libScrollEl.addEventListener('scroll', requestScrolled, { passive: true });

  function showEgg() {
    if (!egg) return;
    egg.hidden = false;
    if (eggOk) eggOk.focus();
  }
  function hideEgg() { if (egg) egg.hidden = true; }
  if (eggOk) eggOk.addEventListener('click', hideEgg);
  if (egg) egg.addEventListener('click', function (e) { if (e.target === egg) hideEgg(); });

  function bumpToggle() {
    var now = Date.now();
    toggleTimes = toggleTimes.filter(function (t) { return typeof t === 'number' && now - t <= EGG_WINDOW; });
    toggleTimes.push(now);
    var hit = toggleTimes.length >= 10;
    if (hit) toggleTimes = [];
    try { sessionStorage.setItem('wc_toggle_times', JSON.stringify(toggleTimes)); } catch (err) {}
    return hit;
  }

  function docFromBase64(id) {
    var el = document.getElementById(id);
    if (!el) return '';
    var raw = atob(el.textContent.trim());
    var bytes = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
    if (window.TextDecoder) return new TextDecoder('utf-8').decode(bytes);
    return decodeURIComponent(escape(raw));
  }
  function getDoc(kind) {
    if (!docCache[kind]) docCache[kind] = docFromBase64('wc-doc-' + kind);
    return docCache[kind];
  }
  function postCompanion(msg) {
    var f = frames.companion;
    if (!f || !f.contentWindow) return;
    try { f.contentWindow.postMessage(msg, '*'); } catch (err) {}
  }
  function syncCompanion() {
    postCompanion({ type: 'wc-init', embedded: true, weOpen: weOpen });
    postCompanion({ type: 'wc-ghost-panel', ghost: true });
  }
  function ensureFrame(kind, cb) {
    if (kind === 'library') { if (cb) cb(); return; }
    if (frameReady[kind]) { syncThemeToFrame(kind); if (cb) cb(); return; }
    if (loading[kind]) { if (cb) loading[kind].push(cb); return; }
    loading[kind] = cb ? [cb] : [];
    var frame = frames[kind];
    if (!frame) { if (cb) cb(); return; }
    var settled = false;
    function finish() {
      if (settled) return;
      settled = true;
      try { frame.onload = null; } catch (err) {}
      frameReady[kind] = true;
      syncThemeToFrame(kind);
      try {
        if (frame.contentWindow) frame.contentWindow.addEventListener('scroll', requestScrolled, { passive: true });
      } catch (err) {}
      if (kind === 'companion') syncCompanion();
      var list = loading[kind] || [];
      loading[kind] = null;
      for (var i = 0; i < list.length; i++) {
        try { list[i](); } catch (err) {}
      }
    }
    frame.onload = finish;
    frame.srcdoc = getDoc(kind);
    setTimeout(finish, 1600);
  }
  function withCompanion(cb) {
    var run = function () {
      requestAnimationFrame(function () {
        requestAnimationFrame(function () { cb(); });
      });
    };
    if (frameReady.companion) run();
    else ensureFrame('companion', run);
  }
  function sendWe(kind) {
    var f = frames[kind];
    if (!f || !f.contentWindow) return;
    try { f.contentWindow.postMessage({ type: 'wc-we-state', open: weOpen }, '*'); } catch (err) {}
  }
  function broadcastWe() { sendWe('calendar'); sendWe('preview'); }

  // 导航栏固定在窗口顶部，三张页面在下面左右平移
  function tfFor(index) {
    return 'translate3d(' + (-(index * 100 / 3)).toFixed(4) + '%, 0, 0)';
  }
  function setTrack(index) { world.style.transform = tfFor(index); }
  function setActiveSheet(name) {
    for (var i = 0; i < sheets.length; i++) {
      sheets[i].classList.toggle('is-active', sheets[i].getAttribute('data-sheet') === name);
    }
  }
  setTrack(0);
  setActiveSheet('library');

  function navigate(view) {
    if (!view || view === current || mode !== 'main') return;
    if (busy) return;
    var target = INDEX[view];
    if (target === undefined) return;
    var from = INDEX[current];
    if (from === undefined) from = 0;
    busy = true;
    paintTabs(view);
    ensureFrame(view, function () {
      requestAnimationFrame(function () {
        var fromTf = tfFor(from);
        var toTf = tfFor(target);
        world.style.transform = fromTf;
        document.body.classList.add('wc-panning');
        function done() {
          world.style.transform = toTf;
          setActiveSheet(view);
          current = view;
          lastMain = view;
          document.body.classList.remove('wc-panning');
          busy = false;
          broadcastWe();
          paintTabs(view);
          requestScrolled();
        }
        if (!world.animate) { done(); return; }
        var a = world.animate([
          { transform: fromTf },
          { transform: toTf }
        ], { duration: PAN_MS, easing: EASE_PAN, fill: 'both' });
        var settled = false;
        function fin() {
          if (settled) return;
          settled = true;
          try { a.cancel(); } catch (err) {}
          done();
        }
        a.finished.then(fin).catch(fin);
        setTimeout(fin, PAN_MS + 160);
      });
    });
  }

  function mainRect() {
    var w = Math.min(MAIN_MAX_W, Math.max(320, window.innerWidth - 48));
    var h = Math.min(MAIN_MAX_H, Math.max(300, window.innerHeight - 48));
    return {
      x: Math.round((window.innerWidth - w) / 2),
      y: Math.round((window.innerHeight - h) / 2),
      w: Math.round(w),
      h: Math.round(h)
    };
  }
  function companionPanelRect() {
    var w = MINI_W, h = MINI_H;
    try {
      var cw = frames.companion && frames.companion.contentWindow;
      if (cw && cw.document) {
        var p = cw.document.getElementById('panel');
        var ww = cw.document.getElementById('we-window');
        var weVis = ww && !ww.classList.contains('hidden') && cw.getComputedStyle(ww).display !== 'none';
        if (weOpen && weVis && p) {
          var r = p.getBoundingClientRect();
          if (r.width > 80 && r.height > 120 && r.width < 900) {
            return { x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) };
          }
        }
      }
    } catch (err) {}
    if (weOpen) {
      return { x: Math.max(12, window.innerWidth - w - 24), y: Math.max(72, Math.round((window.innerHeight - h) / 2)), w: w, h: h };
    }
    return { x: Math.max(12, window.innerWidth - w - 24), y: Math.max(72, window.innerHeight - h - 72), w: w, h: h };
  }
  function applyRect(r) {
    rect = { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.w), h: Math.round(r.h) };
    appWindow.style.left = rect.x + 'px';
    appWindow.style.top = rect.y + 'px';
    appWindow.style.width = rect.w + 'px';
    appWindow.style.height = rect.h + 'px';
    appWindow.style.transform = 'none';
    appWindow.classList.toggle('is-narrow', rect.w < 760);
  }
  function setMiniLayout(on) {
    mode = on ? 'mini' : 'main';
    document.body.classList.toggle('wc-mini-mode', !!on);
    appWindow.classList.toggle('is-mini', !!on);
    paintStatus();
  }
  function cancelRectAnim() {
    if (rectAnim) {
      try { cancelAnimationFrame(rectAnim.raf); } catch (err) {}
      var done = rectAnim.resolve;
      rectAnim = null;
      if (done) { try { done(); } catch (err) {} }
    }
  }
  function easeTween(t) {
    return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  }
  function roundRect(r) {
    return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.w), h: Math.round(r.h) };
  }
  function clampRect(r) {
    var w = Math.max(200, Math.min(window.innerWidth - 16, r.w));
    var h = Math.max(260, Math.min(window.innerHeight - 16, r.h));
    return roundRect({
      x: Math.max(8, Math.min(window.innerWidth - w - 8, r.x)),
      y: Math.max(8, Math.min(window.innerHeight - h - 8, r.y)),
      w: w, h: h
    });
  }
  function fitRect(r) {
    var x = Math.max(8, Math.min(window.innerWidth - 200 - 8, r.x));
    var y = Math.max(8, Math.min(window.innerHeight - 260 - 8, r.y));
    return roundRect({
      x: x, y: y,
      w: Math.max(200, Math.min(window.innerWidth - 8 - x, r.w)),
      h: Math.max(260, Math.min(window.innerHeight - 8 - y, r.h))
    });
  }
  // 拖哪条边就只让那条边顶到屏幕边缘，另一侧保持不动，不会把窗口整体推走
  function boundRect(r, dir, s) {
    var maxR = window.innerWidth - 8, maxB = window.innerHeight - 8;
    if (dir.indexOf('e') >= 0) r.w = Math.min(r.w, Math.max(200, maxR - s.x));
    if (dir.indexOf('s') >= 0) r.h = Math.min(r.h, Math.max(260, maxB - s.y));
    if (dir.indexOf('w') >= 0) {
      r.x = Math.max(8, Math.min(r.x, s.x + s.w - 200));
      r.w = s.x + s.w - r.x;
    }
    if (dir.indexOf('n') >= 0) {
      r.y = Math.max(8, Math.min(r.y, s.y + s.h - 260));
      r.h = s.y + s.h - r.y;
    }
    return roundRect(r);
  }
  var GHOST_W = 1000, GHOST_H = 620;
  function setGhostRect(r) {
    var rr = roundRect(r);
    var sx = rr.w / GHOST_W, sy = rr.h / GHOST_H;
    // 只改 transform，走合成层；圆角和内部标志反向缩放，视觉上始终是 24px 圆角 + 正常比例
    ghost.style.transform = 'translate3d(' + rr.x + 'px,' + rr.y + 'px,0) scale(' + sx.toFixed(5) + ',' + sy.toFixed(5) + ')';
    ghost.style.borderRadius = (24 / sx).toFixed(2) + 'px / ' + (24 / sy).toFixed(2) + 'px';
    var inner = ghost.firstElementChild;
    if (inner) inner.style.transform = 'scale(' + (1 / sx).toFixed(5) + ',' + (1 / sy).toFixed(5) + ')';
  }
  function showGhostAt(r) {
    setGhostRect(r);
    ghost.classList.remove('is-out');
    ghost.classList.add('show');
    appWindow.classList.add('wc-ghost-hidden');
  }
  // 只动顶层玻璃幽灵层，不重排下面的 iframe / 列表，所以拖拽和缩放都能保持顺滑
  function animateGhost(target, duration) {
    return new Promise(function (resolve) {
      cancelRectAnim();
      var from = { x: rect.x, y: rect.y, w: rect.w, h: rect.h };
      var t0 = performance.now();
      function frame(now) {
        var p = Math.min(1, (now - t0) / duration);
        if (p >= 1) {
          rectAnim = null;
          setGhostRect(target);
          resolve();
          return;
        }
        var e = easeTween(p);
        setGhostRect({
          x: from.x + (target.x - from.x) * e,
          y: from.y + (target.y - from.y) * e,
          w: from.w + (target.w - from.w) * e,
          h: from.h + (target.h - from.h) * e
        });
        rectAnim = { raf: requestAnimationFrame(frame), resolve: resolve };
      }
      rectAnim = { raf: requestAnimationFrame(frame), resolve: resolve };
    });
  }
  // 落位：先把真实窗口摆好并完成布局，再让玻璃幽灵淡出，避免看到切换瞬间的卡顿
  function commitGhost(target, endMini) {
    return new Promise(function (resolve) {
      var t = roundRect(target);
      rectAnim = null;
      applyRect(t);
      if (endMini !== undefined) setMiniLayout(!!endMini);
      appWindow.classList.remove('wc-ghost-hidden');
      requestAnimationFrame(function () {
        requestAnimationFrame(function () {
          ghost.classList.add('is-out');
          requestScrolled();
          setTimeout(function () {
            ghost.classList.remove('show', 'is-out');
            resolve();
          }, 180);
        });
      });
    });
  }

  // 主窗口 -> 缩小态：整扇窗连续缩到 Wallpaper Engine 旁边
  function minimizeToCompanion() {
    if (busy || mode !== 'main') return;
    if (egg && !egg.hidden) return;
    lastMain = current || 'library';
    miniCustom = false;
    miniAttached = true;
    var hit = bumpToggle();
    busy = true;
    var from = { x: rect.x, y: rect.y, w: rect.w, h: rect.h };
    withCompanion(function () {
      if (mode !== 'main') { busy = false; return; }
      var target = companionPanelRect();
      showGhostAt(from);
      animateGhost(target, 360).then(function () {
        return commitGhost(target, true);
      }).then(function () {
        busy = false;
        if (hit) setTimeout(showEgg, 180);
      }).catch(function () { busy = false; });
    });
  }

  // 缩小态 -> 主窗口：像自动拖动边框一样连续放大，不是切换到另一个界面
  function expandToMain() {
    if (busy || mode !== 'mini') return;
    var hit = bumpToggle();
    busy = true;
    var from = { x: rect.x, y: rect.y, w: rect.w, h: rect.h };
    var target = mainRect();
    mainCustom = false;
    miniCustom = false;
    miniAttached = true;
    showGhostAt(from);
    animateGhost(target, 420).then(function () {
      return commitGhost(target, false);
    }).then(function () {
      busy = false;
      if (hit) setTimeout(showEgg, 180);
    }).catch(function () { busy = false; });
  }

  // 拖窗口边缘：缩小到阈值自动变成缩小态，放大回阈值自动脱离；主窗口保留用户拖到的尺寸和位置
  function finishResize(handle, pointerId) {
    if (!drag) return;
    var d = drag;
    drag = null;
    document.body.classList.remove('wc-resizing');
    try { handle.releasePointerCapture(pointerId); } catch (err) {}
    handle.removeEventListener('pointermove', onHandleMove);
    handle.removeEventListener('pointerup', onHandleUp);
    handle.removeEventListener('pointercancel', onHandleUp);
    if (!d.moved) return;
    var cur = roundRect(rect);
    var endMini = d.ghost ? !!d.endMini : true;
    if (endMini) {
      busy = true;
      withCompanion(function () {
        var target = companionPanelRect();
        if (!ghost.classList.contains('show')) showGhostAt(cur);
        animateGhost(target, 270).then(function () {
          return commitGhost(target, true);
        }).then(function () {
          busy = false;
        }).catch(function () { busy = false; });
      });
    } else {
      mainCustom = true;
      var fin = fitRect(cur);
      busy = true;
      if (!ghost.classList.contains('show')) showGhostAt(fin);
      commitGhost(fin, false).then(function () {
        busy = false;
      }).catch(function () { busy = false; });
    }
  }
  function onHandleMove(e) {
    if (!drag) return;
    var dx = e.clientX - drag.sx, dy = e.clientY - drag.sy;
    if (!drag.moved && Math.abs(dx) + Math.abs(dy) > 2) {
      drag.moved = true;
      if (mode === 'main') {
        drag.ghost = true;
        drag.endMini = false;
        showGhostAt({ x: rect.x, y: rect.y, w: rect.w, h: rect.h });
      }
    }
    var s = drag.start, r = { x: s.x, y: s.y, w: s.w, h: s.h };
    if (drag.dir.indexOf('e') >= 0) r.w = s.w + dx;
    if (drag.dir.indexOf('w') >= 0) { r.w = s.w - dx; r.x = s.x + dx; }
    if (drag.dir.indexOf('s') >= 0) r.h = s.h + dy;
    if (drag.dir.indexOf('n') >= 0) { r.h = s.h - dy; r.y = s.y + dy; }
    r = boundRect(r, drag.dir, s);
    if (drag.ghost) {
      rect = r;
      setGhostRect(r);
      drag.endMini = r.w < MAIN_MIN_W || r.h < MAIN_MIN_H;
      return;
    }
    applyRect(r);
    var small = r.w < MAIN_MIN_W || r.h < MAIN_MIN_H;
    if (small) {
      drag.endMini = true;
    } else {
      drag.ghost = true;
      drag.endMini = false;
      showGhostAt(rect);
      setGhostRect(rect);
    }
  }
  function onHandleUp(e) {
    if (!drag) return;
    finishResize(e.currentTarget, e.pointerId);
  }
  function onHandleDown(e) {
    if (e.button !== 0 && e.pointerType === 'mouse') return;
    if (busy || drag || (egg && !egg.hidden)) return;
    e.preventDefault();
    e.stopPropagation();
    var handle = e.currentTarget;
    try { handle.setPointerCapture(e.pointerId); } catch (err) {}
    drag = {
      dir: handle.getAttribute('data-dir') || 'se',
      sx: e.clientX, sy: e.clientY,
      start: { x: rect.x, y: rect.y, w: rect.w, h: rect.h },
      moved: false, ghost: false, endMini: null
    };
    document.body.classList.add('wc-resizing');
    handle.addEventListener('pointermove', onHandleMove);
    handle.addEventListener('pointerup', onHandleUp);
    handle.addEventListener('pointercancel', onHandleUp);
  }
  for (var h = 0; h < resizeHandles.length; h++) resizeHandles[h].addEventListener('pointerdown', onHandleDown);

  // ---------- 真实窗口行为：顶栏拖动、迷你面板拖动/脱离、关闭与重新打开 ----------
  function closeApp(reason) {
    if (appClosed) return;
    if (busy || drag || windowDrag || miniDrag) {
      if (reason === 'we') setTimeout(function () { if (!appClosed && !busy && !drag && !windowDrag && !miniDrag) closeApp(reason); }, 110);
      return;
    }
    hideEgg();
    appClosed = true;
    document.body.classList.remove('wc-mini-gaming', 'wc-window-dragging');
    document.body.classList.remove('wc-mini-gaming');
    layer.style.pointerEvents = 'auto';
    appWindow.classList.remove('wc-ghost-hidden', 'wc-detach-pop');
    if (appWindow.animate) {
      try {
        appWindow.animate(
          [{ opacity: 1, transform: 'scale(1)' }, { opacity: 0, transform: 'scale(0.965)' }],
          { duration: 150, easing: 'cubic-bezier(0.4, 0, 0.2, 1)' }
        );
      } catch (err) {}
    }
    setTimeout(function () { if (appClosed) appWindow.classList.add('wc-closed'); }, 110);
    postCompanion({ type: 'wc-app-visible', visible: false });
    if (window.wcShowToast) {
      window.wcShowToast(
        reason === 'we'
          ? 'Wallpaper Engine 已关闭，壁纸日历也跟着收起了 · 点桌面「壁纸日历」可重新打开'
          : '壁纸日历已关闭 · 点桌面「壁纸日历」图标可以重新打开',
        3600
      );
    }
  }
  function reopenApp() {
    if (!appClosed) return;
    appClosed = false;
    appWindow.classList.remove('wc-closed', 'wc-ghost-hidden', 'wc-detach-pop');
    postCompanion({ type: 'wc-app-visible', visible: true });
    var target = mainRect();
    mainCustom = false;
    miniCustom = false;
    miniAttached = true;
    var bw = Math.min(460, Math.max(260, window.innerWidth - 80));
    var bh = Math.min(320, Math.max(220, window.innerHeight - 80));
    var from = {
      x: Math.round((window.innerWidth - bw) / 2),
      y: Math.round((window.innerHeight - bh) / 2),
      w: bw, h: bh
    };
    busy = true;
    rect = roundRect(from);
    showGhostAt(from);
    animateGhost(target, 380).then(function () {
      return commitGhost(target, false);
    }).then(function () {
      busy = false;
      requestScrolled();
    }).catch(function () { busy = false; });
  }
  function followWe() {
    if (appClosed || mode !== 'mini' || busy || drag || windowDrag || miniDrag) return;
    if (!miniAttached || miniCustom) return;
    withCompanion(function () {
      if (mode === 'mini' && !busy && !miniDrag && miniAttached) applyRect(companionPanelRect());
    });
  }
  function onTopbarDrag(e) {
    if (e.button !== 0 || e.pointerType === 'touch' || mode !== 'main' || busy || appClosed || windowDrag) return;
    if (e.target.closest('button, a, .wc-tabs, input, select, .wc-status')) return;
    e.preventDefault();
    var bar = e.currentTarget;
    var sx = e.clientX, sy = e.clientY, ox = rect.x, oy = rect.y;
    var sw = rect.w, sh = rect.h, moved = false;
    windowDrag = { moved: false };
    try { bar.setPointerCapture(e.pointerId); } catch (err) {}
    document.body.classList.add('wc-window-dragging');
    function mv(ev) {
      var dx = ev.clientX - sx, dy = ev.clientY - sy;
      if (!moved && Math.abs(dx) + Math.abs(dy) > 2) { moved = true; windowDrag && (windowDrag.moved = true); }
      if (!moved) return;
      var nx = Math.max(8, Math.min(window.innerWidth - sw - 8, ox + dx));
      var ny = Math.max(8, Math.min(window.innerHeight - sh - 8, oy + dy));
      mainCustom = true;
      applyRect({ x: nx, y: ny, w: sw, h: sh });
    }
    function end() {
      bar.removeEventListener('pointermove', mv);
      bar.removeEventListener('pointerup', end);
      bar.removeEventListener('pointercancel', end);
      document.body.classList.remove('wc-window-dragging');
      windowDrag = null;
    }
    bar.addEventListener('pointermove', mv);
    bar.addEventListener('pointerup', end);
    bar.addEventListener('pointercancel', end);
  }
  function onMiniHeadDown(e) {
    if (e.button !== 0 || mode !== 'mini' || busy || appClosed || miniDrag) return;
    if (e.target.closest('button, a, input, select')) return;
    e.preventDefault();
    var head = e.currentTarget;
    var sx = e.clientX, sy = e.clientY, ox = rect.x, oy = rect.y;
    var sw = rect.w, sh = rect.h, moved = false;
    miniDrag = { moved: false };
    try { head.setPointerCapture(e.pointerId); } catch (err) {}
    document.body.classList.add('wc-window-dragging');
    function mv(ev) {
      var dx = ev.clientX - sx, dy = ev.clientY - sy;
      if (!moved && Math.abs(dx) + Math.abs(dy) > 3) {
        moved = true;
        miniDrag && (miniDrag.moved = true);
        miniCustom = true;
        miniAttached = false;
        paintStatus();
        appWindow.classList.remove('wc-detach-pop');
        void appWindow.offsetWidth;
        appWindow.classList.add('wc-detach-pop');
        setTimeout(function () { appWindow.classList.remove('wc-detach-pop'); }, 300);
      }
      if (!moved) return;
      var nx = Math.max(4, Math.min(window.innerWidth - sw - 4, ox + dx));
      var ny = Math.max(8, Math.min(window.innerHeight - sh - 4, oy + dy));
      applyRect({ x: nx, y: ny, w: sw, h: sh });
    }
    function end() {
      head.removeEventListener('pointermove', mv);
      head.removeEventListener('pointerup', end);
      head.removeEventListener('pointercancel', end);
      document.body.classList.remove('wc-window-dragging');
      miniDrag = null;
      if (!moved) return;
      var target = companionPanelRect();
      var dist = Math.abs(rect.x - target.x) + Math.abs(rect.y - target.y);
      if (dist < 72) {
        busy = true;
        var cur = roundRect(rect);
        if (!ghost.classList.contains('show')) showGhostAt(cur);
        miniAttached = true;
        animateGhost(target, 240).then(function () {
          return commitGhost(target, true);
        }).then(function () {
          busy = false;
          miniCustom = false;
          miniAttached = true;
          paintStatus();
          requestScrolled();
        }).catch(function () { busy = false; });
      } else {
        miniCustom = true;
        miniAttached = false;
        paintStatus();
      }
    }
    head.addEventListener('pointermove', mv);
    head.addEventListener('pointerup', end);
    head.addEventListener('pointercancel', end);
  }
  if (topbar) topbar.addEventListener('pointerdown', onTopbarDrag);
  var miniHeadEl = appWindow.querySelector('.wc-mini-head');
  if (miniHeadEl) miniHeadEl.addEventListener('pointerdown', onMiniHeadDown);
  if (winCloseBtn) winCloseBtn.addEventListener('click', function (e) { e.stopPropagation(); closeApp('user'); });
  if (miniCloseBtn) miniCloseBtn.addEventListener('click', function (e) { e.stopPropagation(); closeApp('user'); });

  function onMiniGame() {
    if (mode !== 'mini' || busy) return;
    document.body.classList.add('wc-mini-gaming');
    layer.style.pointerEvents = 'auto';
    postCompanion({ type: 'wc-game-enter' });
  }
  if (miniGameBtn) miniGameBtn.addEventListener('click', onMiniGame);
  if (miniExpand) miniExpand.addEventListener('click', expandToMain);
  if (minBtn) minBtn.addEventListener('click', minimizeToCompanion);

  // tabs（固定导航栏）
  for (var i = 0; i < tabs.length; i++) {
    (function (a) {
      a.addEventListener('click', function (e) {
        e.preventDefault();
        navigate(a.getAttribute('data-view'));
      });
    })(tabs[i]);
  }

  window.addEventListener('message', function (e) {
    var d = e.data || {};
    if (d.type === 'wc-nav') { navigate(d.view); return; }
    if (d.type === 'wc-open-app') { reopenApp(); return; }
    if (d.type === 'wc-close-app') { closeApp('user'); return; }
    if (d.type === 'wc-we-moved') { followWe(); return; }
    if (d.type === 'wc-expand') { if (appClosed) reopenApp(); else expandToMain(); return; }
    if (d.type === 'wc-minimize') { minimizeToCompanion(); return; }
    if (d.type === 'wc-theme') { applyTheme(d.theme, false); return; }
    if (d.type === 'wc-theme-toggle') { toggleTheme(); return; }
    if (d.type === 'wc-game-state' && d.on === false) {
      document.body.classList.remove('wc-mini-gaming');
      layer.style.pointerEvents = 'auto';
      if (mode === 'mini' && miniAttached) withCompanion(function () { if (mode === 'mini' && !busy) applyRect(companionPanelRect()); });
      return;
    }
    if (d.type === 'wc-we-state') {
      var wasOpen = weOpen;
      weOpen = d.open !== false;
      try { sessionStorage.setItem('wc_we_open', weOpen ? '1' : '0'); } catch (err) {}
      paintStatus();
      broadcastWe();
      if (!weOpen && wasOpen) {
        // 与 Wallpaper Engine 贴合连接时，WE 关闭则插件一起关闭；已脱离则继续独立悬浮
        if (!appClosed && mode === 'mini' && miniAttached) { closeApp('we'); return; }
      }
      if (weOpen && mode === 'mini' && miniAttached && !busy) withCompanion(function () { if (mode === 'mini' && !busy && miniAttached) applyRect(companionPanelRect()); });
    }
  });

  window.addEventListener('resize', function () {
    if (appClosed) return;
    if (busy || drag || windowDrag || miniDrag) return;
    if (mode === 'main') {
      if (!mainCustom) applyRect(mainRect());
      else {
        var w = Math.min(rect.w, window.innerWidth - 16);
        var h = Math.min(rect.h, window.innerHeight - 16);
        applyRect({
          x: Math.max(8, Math.min(window.innerWidth - w - 8, rect.x)),
          y: Math.max(8, Math.min(window.innerHeight - h - 8, rect.y)),
          w: w, h: h
        });
      }
    } else if (mode === 'mini' && miniAttached && !document.body.classList.contains('wc-mini-gaming')) {
      withCompanion(function () { if (mode === 'mini' && !busy && miniAttached) applyRect(companionPanelRect()); });
    }
  });

  applyRect(mainRect());
  setMiniLayout(false);

  // 桌面场景先加载，随后预加载日历与年度日历，尺寸切换时无需等白屏
  setTimeout(function () { ensureFrame('companion'); }, 0);
  setTimeout(function () { ensureFrame('calendar'); }, 120);
  setTimeout(function () { ensureFrame('preview'); }, 260);

  try {
    var qEgg = new URLSearchParams(location.search).get('egg') === '1';
    if (qEgg || sessionStorage.getItem('wc_egg') === '1') {
      sessionStorage.removeItem('wc_egg');
      setTimeout(showEgg, 520);
    }
  } catch (err) {}
  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    document.body.classList.remove('wc-panning', 'wc-resizing', 'wc-window-dragging');
    appWindow.classList.remove('wc-ghost-hidden');
    if (appClosed) appWindow.classList.add('wc-closed');
    ghost.classList.remove('show', 'is-out');
    if (!appClosed && mode === 'main' && !mainCustom) applyRect(mainRect());
    setTrack(INDEX[current] || 0);
  });

  window.wcShowToast = function (text, ms) {
    var el = document.getElementById('toast');
    if (!el) return;
    el.textContent = text;
    el.classList.add('show');
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove('show'); }, ms || 2400);
  };
})();
"""
