# jot-memos-mira 协作说明

Mira 插件「小记」：Obsidian jot-memos 的 Mira 移植版。独立仓库，不修改、不依赖 Obsidian 插件目录。

## 布局

```text
plugin.json                 插件清单：name=jot-memos，pro.mira 扩展（apps / slots / settings）
pro.mira/icon.png           插件卡片与市场图标（方形 PNG，≤128 KB）
pro.mira/ui/app.html        小记面板（自包含 HTML，内联脚本；scope: session，会话内可发给智能体）
pro.mira/ui/capture.html    收件箱顶栏弹层（slot: inbox.header）
pro.mira/ui/settings.html   设置与备份页
docs/PRD.md                 需求、数据模型、非目标
tests/test-pages.py         无头 Chrome 回归（桩 space.storage / space.session）
```

## 硬约束

- 页面运行在沙箱 iframe：禁止 localStorage / sessionStorage / alert / confirm / prompt / 外部 CDN / 网络请求。
- 数据只走 `space.storage`（KV，值 ≤ 256 KB）。key 前缀固定 `jot-memos:`，memo 一 key 一条。
- 权限最小化：只声明 `session:prompt`（会话内小记面板发消息），不声明 `session:read`、`artifact:*`、`net`、`host:run`。
- 只有一个 app 入口 `memos`（`scope: session`）：绑定会话时标题栏显示「发给智能体」选择模式，每张卡片操作区也显示「发送智能体」单条发送按钮；未绑定会话时按普通面板工作且隐藏发送入口。只发给当前绑定会话，不提供选 bot / 智能体列表；发送内容必须来自固定 prompt 模板，`selection` 上限 4000 字符。
- 文案中英双语，走各页顶部 `t(zh, en)`；语言偏好存 `jot-memos:settings.language`。
- 插件 `name` 与仓库名不含 `mira` 品牌词限制：清单 `name` 固定 `jot-memos`，不要改。
- 版本号从 `0.1.0` 起；后续每次发布递增末位：`0.1.1`、`0.1.2`……，并同步 `plugin.json`、`package.json` 与页面内 `VERSION`。

## 常用命令

```sh
P=~/.mirasim/bin/mirasim-publish
$P plugin check .
$P plugin dev .
$P plugin dev --off
$P plugin pack .
python3 tests/test-pages.py
```

## 修改注意

- 三个 html 是源码真源，直接编辑；不要引入构建步骤或外链资源。
- 卡片渲染涉及用户输入：只用 textContent / createTextNode，禁止把用户内容拼进 innerHTML；`setIcon` 仅用于内置 SVG 常量。
- 跨页同步靠 `focus` / `visibilitychange` 与可选的 `space.storage.watch`，不要写轮询定时器。
- 改完跑 `plugin check` 与 `tests/test-pages.py`；真机行为需在 Mira 里用 `plugin dev` 目视确认（复制图片、下载可能受沙箱策略限制）。