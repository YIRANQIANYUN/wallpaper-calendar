# 壁纸日历 · Wallpaper Calendar

> 到什么日子，换什么壁纸。

作者：**LIYI（李意）** · GitHub：[@YIRANQIANYUN](https://github.com/YIRANQIANYUN)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6)
![License](https://img.shields.io/badge/License-Apache_2.0-blue)

一个常驻 Windows 桌面的壁纸日历小工具：按公历 / 农历节日、二十四节气、季节、生日和纪念日自动切换桌面壁纸，支持联动 Steam 版 **Wallpaper Engine**，带壁纸库、日历排期、年度日历和简洁的平面圆角界面。

当前源码版本：**v0.10.1**（原生 Windows 桌面程序，PySide6/Qt 绘制）。Releases 里最新的 Windows 安装包为 **v0.10.1**，更新内容见 [CHANGELOG.md](CHANGELOG.md)。

> **关于反馈**
>
> 这个项目是我业余时间一点点做出来的，也会一直更新下去。大家用的时候遇到 Bug、哪里不顺手，或者有想要的功能，都可以直接提 Issue，或者在 Release 页面留言。每一条我都会看，作者每天都会来看。哪怕只是留一句「跑起来了」或者「这里有点怪」，对我来说都很有帮助。

![壁纸日历 · 壁纸库主界面](docs/screenshots/library.png)

## 视频演示

[![点击观看「壁纸日历」功能演示](docs/videos/demo-cover.png)](https://github.com/YIRANQIANYUN/wallpaper-calendar/blob/main/docs/videos/WallpaperCalendar-v0.10-demo.mp4)

30 秒看完：放大 / 缩小过渡、自定义日子、多屏跟随修复、应用内检查更新，全程真实程序界面录制。

## 下载使用

前往 [Releases](https://github.com/YIRANQIANYUN/wallpaper-calendar/releases/latest) 下载最新的 Windows 压缩包，解压后双击 `WallpaperCalendar.exe` 即可。Release 同时提供单独的 `WallpaperCalendar.exe`，方便手动替换升级。

- 真正单文件桌面程序，不需要浏览器或额外运行库；首次启动解压约 1–3 秒。
- 需要本机安装 Steam 版 **Wallpaper Engine**（AppID `431960`）才能读取工坊壁纸、切换动态壁纸和贴合窗口；没有 Wallpaper Engine 时程序仍可正常启动、浏览界面和使用本地上传壁纸等基础功能。
- 当前发布的 v0.10.1 加入了应用内检查更新（每 4 小时静默查询 GitHub Releases，只获取版本信息，不携带个人数据），以及可选的“冬日工坊推荐刷新”，详见下方「联网与隐私」。
- 更详细的功能说明见 [使用说明.txt](使用说明.txt)。

## 界面预览

| 日历排期 | 年度日历 |
| --- | --- |
| ![日历排期](docs/screenshots/schedule.png) | ![年度日历](docs/screenshots/year.png) |

**伴随面板**：检测到 Wallpaper Engine 主窗口时自动缩小贴合，支持拖拽吸附、脱离与低占用游戏模式。

![伴随面板](docs/screenshots/companion.png)

## 核心功能

- **按日子换壁纸**：公历节日、农历节日（春节 / 元宵 / 端午 / 七夕 / 中秋）、二十四节气、生日、纪念日与季节区间。
- **一年 N 张**：`rules.json` 的 `yearly_plan` 可以把一年切成 N 个槽位常规轮换，节日与纪念日当天临时“插队”，第二天自动回到年度节奏。
- **真实联动 Wallpaper Engine**：自动识别 Steam 安装目录与创意工坊壁纸，通过官方 CLI `openWallpaper` 切换场景 / 视频 / 网页壁纸，并回读 `config.json` 确认，不用封面图冒充壁纸。
- **壁纸库**：自动扫描已安装的 WE 壁纸，按标题 / 标签归类；未识别放入“未归类”。支持跨分类拖拽归类、同分类拖拽排序和撤销。
- **上传自己的壁纸**：支持图片 / 视频，按文件名自动归类，视频通过 Wallpaper Engine 播放。
- **真实冬日工坊推荐**：随包附带经 Steam 官方接口核实的冬日工坊作品；已安装直接应用，未安装引导前往 Steam 订阅。
- **伴随面板**：检测到 Wallpaper Engine 主窗口时自动缩小贴合；支持拖拽脱离、拖回吸附、游戏模式降低占用。
- **日历与年度日历**：未来一年逐条列出“什么日子换什么壁纸”，并可查看 12 个月总览、点击任意日期换壁纸。
- **界面质感**：中性石墨 / 雾白两套主题，支持简洁平面与液态玻璃两种质感，可调透明度、光晕、毛玻璃柔化与折射强度，偏好自动保存。
- **低占用**：事件驱动调度，算好下一次换壁纸时间再休眠；关闭窗口即退出，不残留后台进程。

## v0.10 更新亮点

- **节日彩蛋**：1 至 3 月首次打开主界面弹「新年好」；春节前 2 天至正月初二（2027 年为 2 月 4–7 日）弹「春节快乐」，同一天只弹一次。
- **节日多日轮换**：圣诞 `12-23..12-26`、元旦 `12-31..01-01`（提前 1 天）、国庆 `10-01..10-07`、春节 `lunar_window`（2027 年 2 月 4–7 日，共 4 天）每天轮换同系列壁纸；元宵 2 月 20 日也使用国风节庆喜庆壁纸；其余日子按季节与年度计划走。
- **自定义日子**：年度日历任意日期右键可设为生日 / 纪念日；「自定义日子」管理器支持查看、启停、编辑、删除、跳转和新增，并可选触发时的壁纸风格。
- **更稳的放大 / 缩小过渡**：改为顶层蒙版式快照过渡，快照真正上屏后再切换真窗口，减少闪烁与露桌面；反复缩放不再触发彩蛋弹窗。
- **多屏跟随修复**：按窗口所在显示器贴合 Wallpaper Engine，副屏缩小 / 放大不再跳回主屏；显示器插拔或主屏变化后会自动重新贴合。
- **壁纸库 A–Z 快速跳转**：可按名称首字母筛选，适合记不住完整壁纸名字的时候。
- **应用内检查更新**：设置底部和托盘菜单都能手动检查；发现新版本可弹窗下载、校验并替换重启。
- **界面细节**：设置图标改为简约滑杆样式；设置页脚显示作者 `LIYI（李意）`、Apache-2.0 许可与版本号。

## 从源码运行

环境：Windows 10/11，Python 3.10+。

```powershell
pip install -r requirements.txt

# 启动原生桌面程序
python run_native.py

# 只预览今天会换什么，不改真实壁纸
python -m wallpaper_calendar --once --dry-run

# 模拟某个日期
python -m wallpaper_calendar --once --date 2026-12-25 --dry-run

# 打印 2027 年全年的壁纸轮换计划
python -m wallpaper_calendar --plan 2027

# 导出年度日历预览 HTML
python -m wallpaper_calendar --export-calendar 2027

# 检测 Wallpaper Engine（安装目录 / 工坊壁纸自动分组）
python -m wallpaper_calendar --detect-we
```

### 打包成 exe

```powershell
pip install pyinstaller
pyinstaller --noconfirm --clean WallpaperCalendar.spec
```

产物位于 `dist/WallpaperCalendar.exe`。`WallpaperCalendar.spec` 已内置 `rules.json`、`packs/` 与 `assets/app.ico`。

## 配置 `rules.json`

规则文件在仓库根目录，修改后可在托盘菜单“重新加载配置”或下次唤醒时自动生效。每条规则在 `date` / `range` / `solar_term` / `lunar` / `lunar_window` / `anniversary` 中必须且只能填一项：

| 字段 | 示例 | 说明 |
| --- | --- | --- |
| `date` | `"12-25"` | 每年固定公历日期 |
| `range` | `"12-01..02-28"` | 日期区间，支持跨年；命中区间固定同一张 |
| `lunar` | `"08-15"` / `"闰06-15"` | 农历月日，前缀“闰”匹配闰月 |
| `lunar_window` | `{"anchor": "spring_festival", "from": -2, "to": 1}` | 以农历正月初一为基准的农历窗口，`from`/`to` 为前后天数；可与 `rotate` 搭配做多日轮换 |
| `solar_term` | `"冬至"` 或 `"*"` | 指定节气，`"*"` 表示任意节气 |
| `anniversary` | `{"month": 10, "day": 3, "since": 2024}` | 公历纪念日，`since` 用于计算周年 |

通用字段：`name`（规则名）、`pack`（壁纸包 ID）、`wallpaper`（可选，指定包内某一张图）、`message`（触发当天提示文案，支持 `{term}` `{years}` `{date}` `{weekday}` `{lunar}`）、`priority`（数字越大越优先）、`enabled`（设为 `false` 临时关闭）。

## 壁纸包格式

```text
packs/
└── christmas/
    ├── manifest.json
    ├── 01-christmas.jpg
    ├── 02-christmas.jpg
    └── 03-christmas.jpg
```

`manifest.json` 示例：

```json
{
  "name": "christmas",
  "title": "圣诞系列",
  "description": "红绿暖光、雪夜与礼物。",
  "tags": ["christmas", "winter"],
  "color": "#B5523B",
  "cover": "01-christmas.jpg",
  "wallpapers": ["01-christmas.jpg", "02-christmas.jpg", "03-christmas.jpg"]
}
```

`wallpapers` 可省略，省略时自动读取目录下所有图片（jpg / jpeg / png / webp / bmp）。建议图片 16:9（1920×1080 或更高）。

## 数据位置

```text
%LOCALAPPDATA%\WallpaperCalendar\state.json        主题、外观偏好、预设、用户归类与排序
%LOCALAPPDATA%\WallpaperCalendar\uploads.json      上传记录
%LOCALAPPDATA%\WallpaperCalendar\uploads\          上传的壁纸文件
%LOCALAPPDATA%\WallpaperCalendar\winter_online.json 冬日工坊推荐缓存（可选）
```

## 项目结构

```text
.
├── wallpaper_calendar/
│   ├── __main__.py          # 命令行入口
│   ├── native_app.py        # 原生 Windows 桌面程序（PySide6 单文件 exe 入口）
│   ├── app.py               # 托盘常驻程序与事件驱动调度
│   ├── calendar_cn.py       # 农历、节气、节日信息
│   ├── rules.py             # 规则解析、优先级、年度槽位与选图
│   ├── packs.py             # 壁纸包加载与确定性选图
│   ├── planner.py           # 年度计划、下次切换日期与日历导出
│   ├── switcher.py          # Windows 静态壁纸设置
│   ├── wallpaper_engine.py  # Wallpaper Engine 探测、工坊扫描与官方 CLI
│   ├── workshop_catalog.py  # 冬日工坊真实推荐与可选在线刷新
│   ├── classify.py          # 工坊壁纸按标题 / 标签自动归类
│   └── docking.py           # 伴随面板贴合、吸附、脱离几何计算
├── packs/                   # 示例壁纸包
├── assets/app.ico           # 应用图标
├── docs/screenshots/        # README 界面截图
├── docs/videos/             # 功能演示视频与封面
├── rules.json               # 默认规则
├── run_native.py            # 原生桌面程序入口
├── WallpaperCalendar.spec   # PyInstaller 打包配置
├── version_info.txt         # Windows exe 文件版本信息
├── CHANGELOG.md             # 版本更新日志
├── requirements.txt
├── 使用说明.txt
├── NOTICE                   # 版权与署名声明
└── LICENSE                  # Apache License 2.0
```

## 说明

- 多显示器目前统一设置为同一张填充壁纸，单独为每块屏幕指定不同壁纸在路线图中。
- 原生程序的“设为桌面壁纸”只对已安装的 Wallpaper Engine 壁纸和本地上传文件生效；未订阅的工坊推荐会引导前往 Steam 订阅。
- 如你在 Wallpaper Engine 中开启了自己的壁纸播放列表，建议关闭自动切换，避免两边同时换壁纸。

## 反馈与建议

遇到 Bug 或有功能建议，欢迎提交 [Issue](https://github.com/YIRANQIANYUN/wallpaper-calendar/issues)。反馈时尽量附上：

- Windows 版本与 Wallpaper Engine 版本；
- 复现步骤、预期结果和实际结果；
- 相关截图或报错信息。

## 联网与隐私

- 仅在你主动点击“刷新工坊冬日”时访问 Steam 公共接口，用于刷新创意工坊推荐缓存；访问失败会静默保留本地缓存。
- 程序不会上传你的本地壁纸、上传记录、配置或个人信息。
- v0.10.1 的应用内检查更新会访问 GitHub Releases，只获取版本号、更新说明与安装包校验信息，不会携带任何个人数据。

## 免责声明

- 本项目是个人独立开源项目，与 **Wallpaper Engine、Valve、Steam 或 Microsoft** 无任何官方关联，也未获得其赞助或认可。
- Wallpaper Engine、Steam 等名称与商标归各自权利人所有。使用本项目切换动态壁纸前，请确认你已通过正规渠道安装并拥有 Wallpaper Engine。
- 本程序按“现状”提供，不保证与未来版本 Wallpaper Engine 的兼容性；使用风险由使用者自行承担。

## 素材与许可

- **代码**：以 [Apache-2.0](LICENSE) 许可开源，版权与署名信息见 [NOTICE](NOTICE)。
- **图标与示例壁纸**：`assets/` 与 `packs/` 中的图标、示例壁纸仅用于本项目的功能演示与展示，版权归作者或各自原权利人所有，不随 Apache-2.0 代码许可单独授权用于商业再分发。如你是权利人并希望补充署名或下架，请提交 Issue 联系。
- **用户壁纸**：你自行上传或通过 Wallpaper Engine 创意工坊使用的壁纸仍归原权利人所有；本程序仅在本机调用，不上传、不再分发。

## License

代码采用 [Apache-2.0](LICENSE) 许可，Copyright 2026 李意 (LIYI)；图标与示例壁纸的许可范围见上方「素材与许可」。