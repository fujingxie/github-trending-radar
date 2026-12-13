# GitHub Trending Radar

一个用 Python 生成中文 GitHub 项目日报、用 macOS 菜单栏查看热榜的本地工具。菜单栏一次显示一个项目，可切换上一条、下一条和历史日期，并打开项目或完整日报。

仓库只包含代码与一份**经过裁剪的示例数据**。示例取自 2026-12-13 的抓取结果：2 条 Trending、1 条近 7 天新项目、1 条近 30 天新项目；它不是当天完整榜单。示例位于 `examples/`，实际运行生成的 `data/` 和 `日报/` 不会被 Git 跟踪。

## 界面截图

**今日热榜：**一次显示一个项目，左侧是名称与涨星数，右侧是通俗比喻和事实说明。

<img src="docs/screenshots/menubar-today-actual.png" alt="实际运行的 macOS 菜单栏今日热榜" width="680">

**历史热榜：**从日期菜单选择往期榜单，再逐条浏览。

<img src="docs/screenshots/menubar-history-actual.png" alt="实际运行的 macOS 菜单栏历史热榜" width="680">

**中文日报：**可按日期查看洞察、Trending 和新项目榜。

<img src="docs/screenshots/report-example.png" alt="裁剪示例数据生成的中文 HTML 日报" width="800">

两张菜单栏截图来自本机的完整榜单；仓库内只附两条 Trending 示例。日报截图由仓库里的裁剪示例生成。

## 一个项目的文案案例

菜单栏中的项目说明来自 [`examples/data/menu_copy/2026-12-13.json`](examples/data/menu_copy/2026-12-13.json)。例如：

```json
{
  "cloudflare/security-audit-skill": {
    "fact": "用于多阶段代码安全审计的 Agent Skill，输出可机器读取的核查结果",
    "analogy": "像按清单分轮检查代码风险的审计员",
    "needs_review": false
  }
}
```

发布后，菜单栏读取 [`examples/data/menu_feed/2026-12-13.json`](examples/data/menu_feed/2026-12-13.json) 中的完成态条目；[示例日报](examples/日报/2026-12-13.html)展示同一天的网页视图。真实使用时，文案应按仓库事实核对，不能仅凭星数推断需求。

## 环境

- Python 3.9+，仅用标准库；推荐 Python 3.11+。
- 构建菜单栏应用需要 macOS 14+ 和 Xcode Command Line Tools（提供 `swiftc`、`codesign`）。本机临时签名无需付费 Apple Developer 账号。
- 可选环境变量 `GITHUB_TOKEN` 用于提高 GitHub API 限额。不要把 Token 写进仓库。

## 先看示例

```bash
cp -R examples/data/. data/
cp -R examples/日报/. 日报/
python3 -m unittest discover -s tests -v
python3 collect.py --render 2026-12-13
open 日报/index.html
scripts/build_menubar_app.sh
build/需求雷达.app/Contents/MacOS/需求雷达 --check-feeds
```

这两条复制命令会在本地放入一份菜单栏可直接读取的示例快照。已有本地数据时跳过复制，以免覆盖。应用会读取当前仓库下 `data/menu_feed/` 中已发布的 JSON 快照。要在自己的 Mac 上登录后自动启动：

```bash
scripts/install_menubar_app.sh
```

安装脚本会把应用复制到 `~/Applications/需求雷达.app`，并创建用户级 LaunchAgent。首次运行需允许系统通知。应用启动时只读取已有快照；运行期间出现当天的新快照时，才会发一次本地通知。

## 生成自己的日报

在项目根目录运行：

```bash
python3 collect.py
```

脚本从 GitHub Search 和 Trending 收集数据，写入 `data/YYYY-MM-DD.json`，并生成初版 HTML。随后按顺序完成：

1. 查看 `data/待翻译.json`，把准确的中文简介和话题译文补进 `data/zh.json`。
2. 写入 `data/洞察/YYYY-MM-DD.json`，包含非空的 `highlights`、`trends`、`opportunities` 数组；区分观察事实和推断。
3. 为当天每个 Trending 项目写入 `data/menu_copy/YYYY-MM-DD.json`，以 `owner/repo` 为键，提供中文 `fact`（最多 70 字）、可选 `analogy`（最多 50 字）和布尔值 `needs_review`。
4. 重渲染并发布完成态快照：

```bash
python3 collect.py --render YYYY-MM-DD
python3 menu_feed.py publish YYYY-MM-DD
```

发布器会检查热榜非空、翻译待办为空、洞察与 HTML 存在、每条项目都有文案。已经发布的日期默认不会覆盖；需要修订时使用 `python3 menu_feed.py publish YYYY-MM-DD --replace`。不要把 GitHub Trending 的“今日新增星数”和两次本地采样的星数差当成同一种指标。

**每日翻译、事实核对、洞察和比喻目前需要人工或自行配置的 Agent 完成。**原项目使用本机 Codex 定时任务；这份公开仓库不包含该账户级任务，也没有自动向 GitHub 推送日报。只克隆仓库不会每天自动更新。

## 目录

```text
collect.py                 GitHub 数据采集与日报渲染入口
report_html.py             静态 HTML 日报与日历
menu_feed.py               菜单栏快照校验和发布
macapp/Sources/            SwiftUI 菜单栏应用
scripts/                   本机构建与安装脚本
tests/                     快照发布器测试
examples/                  一天的裁剪示例数据与 HTML
data/、日报/                本地运行时数据，默认不提交
```

构建脚本会把当前仓库的绝对路径写入本机 App 的 `Info.plist`，因此每位使用者都要在自己的克隆目录重新构建。`build/` 不进 Git。公开源码不等于提供已签名的安装包；面向其他 Mac 用户分发安装包，需要另行处理 Developer ID 签名与公证。

## 数据与限制

榜单及仓库介绍来自 GitHub 页面和仓库自述，可能变化或包含未经核实的主张。示例数据只是演示格式，不构成项目推荐。热度不等于真实需求；运行或下载第三方仓库前请核对来源。

## 许可证

代码采用 [MIT License](LICENSE)。示例中的第三方项目名称、链接与简介仍归各自权利人所有。
