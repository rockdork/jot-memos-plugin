> 🔴 **本仓只是工作区的一部分——公共内容在上一层 `~/Projects/`，不在这里。**
>
> **每次对话开始，先读 `~/Projects/AGENTS.md`（工作区红线）。** 其余按场景往上找：
>
> | 我正在做 | 去上层 `~/Projects/` 找 |
> |---|---|
> | commit / push / 发版 / 双推 | `infra/remotes.md` + `scripts/publish.sh` |
> | 部署 / nginx / systemd / 换服务器 | `infra/server.md`（另见 `AGENTS.md` 部署红线） |
> | 建仓 / token / SSH key / 远端地址 | `infra/remotes.md` |
> | 新建项目 / 接入新仓 / 换机器 | `AGENTS.md` §九 |
> | 拿不准某个做法是否被禁止 | `AGENTS.md` |
> | 跨产品规划 / 动到别处 | `docs/` |
> | 做插件 / 插件命名·版本·发版 | `docs/plugin-standard.md` |

# AGENTS.md · jot-memos-mira（Jot Memos for Mira）

> Mira 插件「小记」：Obsidian `jot-memos` 的 Mira 移植版。产品规格见 [docs/PRD.md](docs/PRD.md)，使用说明见 [README.md](README.md)。
> 通用插件规则见 `~/Projects/docs/plugin-standard.md`，本文件只写本仓专属约束。

## 布局

```text
plugin.json                 插件清单：name=jot-memos，pro.mira 扩展（apps / slots / settings），版本真源
pro.mira/icon.png           插件卡片与市场图标（方形 PNG，≤128 KB）
pro.mira/ui/app.html        小记面板（自包含 HTML，内联脚本；scope: session）
pro.mira/ui/capture.html    收件箱顶栏弹层（slot: inbox.header）
pro.mira/ui/settings.html   设置与备份页
docs/PRD.md                 需求、数据模型、非目标、变更日志
tests/test-pages.py         无头 Chrome 回归（桩 space.storage / space.session）
```

## 约束

- **沙箱页面**：禁止 `localStorage` / `sessionStorage` / `alert` / `confirm` / `prompt` / 外部 CDN / 网络请求。
- **数据只走 `space.storage`**（KV，值 ≤ 256 KB），key 前缀固定 `jot-memos:`，memo 一 key 一条。
- **权限最小化**：只声明 `session:prompt`；🚫 不声明 `session:read` / `artifact:*` / `net` / `host:run`。
- **单一入口**：只有一个 app `memos`（`scope: session`）；绑定会话时才显示「发给智能体」多选与单条发送；发送内容必须来自固定 prompt 模板，`selection` 上限 4000 字符。
- **清单 `name` 固定 `jot-memos`**，与 Obsidian 版同 id，但仓库独立、不共享文件与安装目录。
- **三个 html 是源码真源**：直接编辑，不引入构建步骤或外链资源。
- **版本**：真源 `plugin.json` 的 `version`；发版时同步 `package.json` 与 `app.html` / `settings.html` 内的 `VERSION` 常量。

## 常用命令

```sh
P=~/.mirasim/bin/mirasim-publish
$P plugin check .      # 校验清单并打包页面
$P plugin dev .        # 热挂载到本机 Mira
$P plugin dev --off    # 卸载
$P plugin pack .       # 产出 dist-plugin
python3 tests/test-pages.py   # 无头 Chrome 回归（需本机 Chrome）
```
