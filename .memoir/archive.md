## 项目定位

GitHub Trending Radar 是本地运行的中文 GitHub 项目日报和 macOS 菜单栏热榜工具。公开版仅包含代码与一份裁剪示例数据。

## 技术栈与设计

Python 标准库采集 GitHub Search / Trending、渲染静态 HTML 和发布完成态 JSON；SwiftUI 菜单栏应用读取本地快照。每日人工或 Agent 校对的中文文案在快照发布前写入。

## 运行部署运维

运行 `python3 collect.py` 抓取数据，完成翻译、洞察和菜单文案后，执行 `python3 collect.py --render YYYY-MM-DD` 与 `python3 menu_feed.py publish YYYY-MM-DD`。macOS 应用通过 `scripts/install_menubar_app.sh` 在本机构建安装。

公开仓库位于 `https://github.com/fujingxie/github-trending-radar`，默认分支为 `main`。公开仓库只跟踪 `examples/` 中的裁剪示例，运行时 `data/` 和 `日报/` 默认忽略。

## 待办与已知问题

公开版不包含原作者账户中的 Codex 定时任务，也没有 GitHub Actions 自动发布。构建出的本机应用使用临时签名，面向其他用户的安装包尚未签名和公证。
