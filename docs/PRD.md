# Jot Memos for Mira · PRD

## 背景

Obsidian 插件 jot-memos（v1.0.1）已经有完整的速记体验，但只能活在 Obsidian 的 Vault 里。Mira 插件框架（`extensions["pro.mira"]`）提供了沙箱页面、收件箱顶栏 slot、独立 app 页、设置页和本机 KV 存储，足以承载同一套体验。

## 目标

在 Mira 里做一个「随手记 → 管起来 → 分享出去」的速记插件：

1. 收件箱顶栏一键速记（slot 弹层）。
2. 完整小记面板：卡片流、`#标签`筛选、搜索、置顶、归档/还原、长文折叠、原地编辑、任务勾选、删除后 5 秒撤销。
3. 分享（4 套模板，复制 / 保存 PNG，截断注明）。
4. 设置页：语言、默认展示方式、默认分享模板、JSON / Markdown 导出与导入、上次备份时间与超期提醒。
5. 同一个「小记」面板在绑定会话时支持发送给小记：标题栏「发给智能体」可勾选一条或多条发送，卡片操作区「发送智能体」可单条直发，均带固定模板发进当前会话（`space.session.send`）；不绑定会话时就是普通管理面板，只有一个插件入口。
6. 权限最小化：只申请 `session:prompt`，不申请 `session:read`，上架审核成本尽量低。

## 功能状态

| 能力 | 状态 | 说明 |
|---|---|---|
| 收件箱顶栏速记弹层（slot） | ✅ | Enter 记下、草稿、标签联想、最近 5 条 |
| 小记面板 | ✅ | 卡片流、标签筛选/管理、搜索、置顶、归档、折叠、原地编辑、任务勾选、5 秒撤销 |
| 分享图 | ✅ | 四套模板，复制 / 保存 PNG，截断注明 |
| 设置与备份 | ✅ | 语言、默认展示、默认模板、JSON / Markdown 导入导出、备份超期提醒 |
| 发给当前会话的智能体 | ✅ | 多选 / 单条发送，固定模板，上限 4000 字，仅 `session:prompt` |
| 中英双语 | ✅ | `t(zh, en)`，`auto` 跟随宿主 |

## 非目标

- 选择指定 bot / 智能体列表发送（当前 Mira SDK 不支持；只能发到当前绑定会话）。
- 读取会话标题、消息或智能体名称（不申请 `session:read`，面板只静态提示「发送到当前会话」）。
- 纯 Markdown 文件作为数据真源（Mira 插件页面无文件系统；走本地程序需 `host:run`，链路重）。
- `[[双链]]`（无 Vault / metadataCache）。
- 在主编辑区打开小记（无对等能力）。
- 全局快捷键唤起（Mira keybindings 只绑定命令，不能打开插件页面）。

## 入口形态

| 形态 | 清单位置 | 用途 |
|---|---|---|
| 收件箱顶栏弹层 | `contributes.slots[slot=inbox.header]`，`ui: capture.html`，width 420 / maxHeight 520 | 快速记一条、看最近 5 条 |
| 独立面板页 | `contributes.apps[id=memos]`，`ui: app.html`，desktop + web | 完整管理 |
| 设置页 | `contributes.settings.ui`；同一套设置在面板右上角「⋯ › 设置」弹窗中也有一份 | 偏好与备份，两处共用 `jot-memos:settings` |
| 小记面板（会话可绑定） | `contributes.apps[id=memos, scope=session]`，`ui: app.html`，desktop + web，含 `prompts` | 管理小记；在会话内打开时额外提供「发给智能体」模式 |

## 权限与发送

- 清单声明 `permissions: ["session:prompt"]`（高风险，上架时人工复核）；不声明 `session:read`。
- 入口：仅一个 app 入口「小记」。绑定会话时（`space.session.bound()` 为 true）标题栏显示「发给智能体」按钮，进入后在当前列表卡片上显示复选框、底部显示发送条；同时每张未归档卡片操作区有一个「发送智能体」按钮，点一下单独发送该条。未绑定会话或查看归档时隐藏所有发送入口，按普通面板使用。
- 发送：`space.session.send("send-memos", text)`，须由点击触发；`text` 为选中未归档小记正文按置顶优先、时间倒序以空行连接。发送成功后退出选择模式并清空勾选。
- 校验：选中正文拼接后超过 4000 字符时禁用发送并提示少选几条；发送成功清空勾选，失败保留勾选并按 `no_session` / `needs_gesture` / `not_granted` / `not_open_to_you` 给出提示。
- 固定模板（manifest `prompts[0]`）：`来自「小记」：\n\n{selection}`。

## 数据模型

`space.storage`（默认 user 范围，本机）：

- `jot-memos:memo:<id>`：`{ id, createdMs, body, pinned, archived }`
  - `id`：`YYYYMMDD-HHmmss-xxxxxx`
  - 标签读取时由 `body` 中 `#tag` 正则解析，不落库
- `jot-memos:settings`：`{ language: "auto"|"zh"|"en", defaultFullText: boolean, shareTemplate: "paper"|"warm"|"dark"|"mint", lastBackupAt: number, backupSnoozedUntil: number }`
- `jot-memos:draft`：面板输入框草稿字符串
- `jot-memos:draft:capture`：弹层输入框草稿字符串（与面板分开，避免互相覆盖/重复提交）

## 备份格式

- JSON：`{ app: "jot-memos", format: 1, exportedAt, memos: [{ created, createdMs, pinned, archived, body }] }`
- Markdown：每条 `<!-- memo:{"createdMs":…,"pinned":…,"archived":…} -->` + 正文，可原样回导。
- 导入：追加新小记；`createdMs + body` 相同的条目跳过。
- 备份提醒：有内容时导出成功写入 `lastBackupAt`；从未备份或距上次超过 7 天时，面板顶部显示提醒条（可忽略 3 天），设置页标黄。没有小记时导出不标记备份、状态保持中性。
- 删除确认文案与撤销一致：删除后 5 秒内可撤销，之后不可恢复。
- 草稿恢复时自动把光标放到末尾并滚到可见位置；输入超过高度后按光标位置自动跟随滚动。

## 稳定性与性能要点

- 增删改只更新内存列表并重绘当前页面，不再每次操作全量重读存储；跨页同步靠 `focus` / `visibilitychange` 与 `space.storage.watch`（本地写入后 1.5s 内忽略自身回调）。
- 删除先移除存储 key，再给出 5 秒撤销条，撤销时原 id 写回。

## 验收

- `mirasim-publish plugin check .` 0 findings。
- `tests/test-pages.py` 全部 PASS：增删改查、标签、搜索、置顶、归档、折叠、标签联想、分享弹窗、快捷键弹窗、草稿、导入导出、面板内发送模式/未绑定/超限/权限错误。
- `plugin dev` 挂载后在 Mira 实机走查（浅色 / 深色）：slot 弹层、面板、设置页、会话内发送模式、复制/保存图片。

## 技术约束

- 源码形态：`pro.mira/ui/*.html` 三个自包含页面即源码，直接编辑，无构建步骤、无外链资源。
- 页面跑在沙箱 iframe：🚫 禁止 `localStorage` / `sessionStorage` / `alert` / `confirm` / `prompt` / 外部 CDN / 网络请求。
- 数据只走 `space.storage`（KV，值 ≤ 256 KB），key 前缀固定 `jot-memos:`。
- 权限最小化：只声明 `session:prompt`；🚫 不声明 `session:read` / `artifact:*` / `net` / `host:run`。
- 版本真源：`plugin.json` 的 `version`（Mira 市场只读它），`package.json` 与页面内 `VERSION` 常量发版时同步。
- 类名前缀：面板 `.st-` / 设置页 `.st-`（见 `pro.mira/ui/*.html` 内联样式）。
- 插件清单 `name` 固定 `jot-memos`，与 Obsidian 版同 id，但仓库独立、不共享文件。

## 变更日志

- **0.1.1**（2026-12-18）— 仓库更名为 `jot-memos-plugin` 避开市场保留词；内联 SVG 图标表拆行以通过市场源码检查。
- **0.1.2**（2026-12-22）— 更新插件图标为「叠起来的小记」（陶土橙主卡 + 松绿底卡），新增 Mira 市场封面 `pro.mira/cover.png`（1200×675），`plugin.json` 增加 `extensions["pro.mira"].cover`。
- **0.1.0**（2026-12-18）— 首个公开版本：收件箱速记弹层、小记面板（卡片流 / 标签 / 搜索 / 置顶 / 归档 / 原地编辑 / 任务勾选 / 撤销）、四套分享模板、发给当前会话智能体（多选 / 单条，上限 4000 字）、设置与 JSON / Markdown 备份。
- **0.1.3**（2026-12-24）— 市场卡片的插件描述改为中文（`plugin.json` 的 `description`，市场直接读取该字段显示）；版本号 0.1.2 → 0.1.3（同步 `package.json` 与 `app.html` / `settings.html` 内的 `VERSION`）。
