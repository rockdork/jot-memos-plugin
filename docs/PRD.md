# Jot Memos for Mira · PRD

## 背景

Obsidian 插件 jot-memos（v1.0.1）已经有完整的速记体验，但只能活在 Obsidian 的 Vault 里。Mira 插件框架（`extensions["pro.mira"]`）提供了沙箱页面、收件箱顶栏 slot、独立 app 页、设置页和本机 KV 存储，足以承载同一套体验。

## 目标

在 Mira 里做一个「随手记 → 管起来 → 分享出去」的速记插件：

1. 收件箱顶栏一键速记（slot 弹层）。
2. 完整小记面板：卡片流、`#标签`筛选、搜索、置顶、归档/还原、长文折叠、原地编辑、任务勾选。
3. 分享为图片（4 套模板，复制 / 保存 PNG）。
4. 设置页：语言、默认展示方式、默认分享模板、JSON / Markdown 导出与导入。
5. 零权限，上架审核成本最低。

## 非目标（v0.1）

- 纯 Markdown 文件作为数据真源（Mira 插件页面无文件系统；走本地程序需 `host:run`，链路重）。
- `[[双链]]`（无 Vault / metadataCache）。
- 在主编辑区打开小记（无对等能力）。
- 全局快捷键唤起（Mira keybindings 只绑定命令，不能打开插件页面）。

## 入口形态

| 形态 | 清单位置 | 用途 |
|---|---|---|
| 收件箱顶栏弹层 | `contributes.slots[slot=inbox.header]`，`ui: capture.html`，width 420 / maxHeight 520 | 快速记一条、看最近 5 条 |
| 独立面板页 | `contributes.apps[id=memos]`，`ui: app.html`，desktop + web | 完整管理 |
| 设置页 | `contributes.settings.ui` | 偏好与备份 |

## 数据模型

`space.storage`（默认 user 范围，本机）：

- `jot-memos:memo:<id>`：`{ id, createdMs, body, pinned, archived }`
  - `id`：`YYYYMMDD-HHmmss-xxxxxx`
  - 标签读取时由 `body` 中 `#tag` 正则解析，不落库
- `jot-memos:settings`：`{ language: "auto"|"zh"|"en", defaultFullText: boolean, shareTemplate: "paper"|"warm"|"dark"|"mint" }`
- `jot-memos:draft`：输入框草稿字符串（capture 页与 app 页共用）

## 备份格式

- JSON：`{ app: "jot-memos", format: 1, exportedAt, memos: [{ created, createdMs, pinned, archived, body }] }`
- Markdown：每条 `<!-- memo:{"createdMs":…,"pinned":…,"archived":…} -->` + 正文，可原样回导。
- 导入：追加新小记；`createdMs + body` 相同的条目跳过。

## 验收

- `mirasim-publish plugin check .` 0 findings。
- `tests/test-pages.py` 全部 PASS：增删改查、标签、搜索、置顶、归档、折叠、标签联想、分享弹窗、快捷键弹窗、草稿、导入导出。
- `plugin dev` 挂载后在 Mira 实机走查（浅色 / 深色）：slot 弹层、面板、设置页、复制/保存图片。