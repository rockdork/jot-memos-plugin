# Jot Memos for Mira · PRD

## 背景

Obsidian 插件 jot-memos（v1.0.1）已经有完整的速记体验，但只能活在 Obsidian 的 Vault 里。Mira 插件框架（`extensions["pro.mira"]`）提供了沙箱页面、收件箱顶栏 slot、独立 app 页、设置页和本机 KV 存储，足以承载同一套体验。

## 目标

在 Mira 里做一个「随手记 → 管起来 → 分享出去」的速记插件：

1. 收件箱顶栏一键速记（slot 弹层）。
2. 完整小记面板：卡片流、`#标签`筛选、搜索、置顶、归档/还原、长文折叠、原地编辑、任务勾选、删除后 5 秒撤销。
3. 分享为图片（4 套模板，复制 / 保存 PNG，截断注明）。
4. 设置页：语言、默认展示方式、默认分享模板、JSON / Markdown 导出与导入、上次备份时间与超期提醒。
5. 同一个「小记」面板在绑定会话时支持「发给智能体」模式：勾选一条或多条小记，带固定模板发进当前会话（`space.session.send`）；不绑定会话时就是普通管理面板，只有一个插件入口。
6. 权限最小化：只申请 `session:prompt`，不申请 `session:read`，上架审核成本尽量低。

## 非目标

- 选择指定 bot / 智能体列表发送（当前 Mira SDK 不支持；只能发到当前绑定会话）。
- 卡片级「发送智能体」单条直发按钮（与标题栏多选发送并存）。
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
- 固定模板（manifest `prompts[0]`）：`下面是我从「小记」里选出的内容，请先阅读，再按你的判断帮我整理或回应。\n\n{selection}`。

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