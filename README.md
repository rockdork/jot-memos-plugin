# Jot Memos for Mira（小记）

把 Obsidian 插件 [jot-memos](https://github.com/rockdork/jot-memos) 的速记体验搬到 Mira 的插件：收件箱顶栏点一下就能记，完整面板里管标签、搜索、置顶、归档、编辑和分享图。数据只存在本机 Mira 的插件存储里；除了主动使用「发给智能体」时申请 `session:prompt`，不依赖任何其他权限。

> 这是独立的 Mira 插件仓库，和 Obsidian 版 jot-memos 互不影响，不共享文件与安装目录。

## 预览

![小记面板](docs/screenshots/app.png)
![收件箱顶栏速记弹层](docs/screenshots/capture.png)
![分享](docs/screenshots/share.png)

## 功能

- **速记弹层**：收件箱顶栏「记一条」入口，Enter 记下、Shift+Enter 换行，草稿自动保存，标签联想补全，底部显示最近 5 条。
- **小记面板**：卡片流、标签筛选、标签管理（重命名 / 删除）、关键词搜索、置顶、归档/还原、长文折叠展开、双击卡片或在「⋯」菜单点「编辑」原地编辑，删除后 5 秒内可撤销。
- **编辑增强**：输入区语法高亮（标签、加粗、列表、任务）、格式栏、标签联想补全、列表 / 任务续行、任务复选框点击切换。
- **分享**：四套模板（纸白 / 暖纸 / 墨黑 / 青笺），复制图片或保存 PNG，内容被截断时在图上注明。
- **设置页**：界面语言（自动 / 中文 / English）、默认展示方式、默认分享模板、数据备份（导出 JSON / Markdown，导入 JSON / Markdown 文本）；自动记录上次备份时间，超过 7 天标黄提醒，面板顶部也会出现备份提醒条（可忽略 3 天）。可从 Mira 设置 › 插件 › 小记 › 设置 进入，也可在小记面板右上角「更多 › 设置」打开弹窗；两处共用同一份设置数据。
- **发给当前会话的智能体**：同一个「小记」面板在会话里打开时，标题栏会多一个「发给智能体」按钮；点击后直接在小记列表里勾选一条或多条，点底部「发给智能体」带固定模板发进当前会话。每条卡片本身也有一个「发送智能体」操作，点一下就把这条单独发进当前会话。内容上限 4000 字，超限会拦截并提示。只有一个插件、一个入口。
- **权限最小化**：只申请 `session:prompt`（高风险，上架时市场人工复核）；不需要 `session:read`、`artifact:*`、`net` 或 `host:run`，不使用时和零权限插件一样只读写 `space.storage`。

## 权限与数据说明

- 唯一权限 `session:prompt` 只用于用户点击「发给智能体」或「发送智能体」时，通过固定模板把所选小记正文（单次最多 4000 字）发进当前会话。
- 不读取会话标题、历史消息或智能体信息，不申请 `session:read`；不点击不会发送。
- 小记、设置与草稿只存放在本机 `space.storage`，不联网、不上传；备份文件由用户主动导出到本机。

## 安装

需要 Mira 已开启插件功能（Settings › Plugins 里有 Mira plugins 分页）。

### 本地试用（开发挂载）

```sh
/Users/shizhu/.mirasim/bin/mirasim-publish plugin dev /Users/shizhu/Projects/jot-memos-mira
# 卸载
/Users/shizhu/.mirasim/bin/mirasim-publish plugin dev --off
```

### 打包后安装到本机

```sh
/Users/shizhu/.mirasim/bin/mirasim-publish plugin pack .
# 然后在 Mira：Settings › Plugins › Mira plugins › Add your own › 从本地文件夹选择 dist-plugin
```

或用 CLI（会给整台电脑安装，用前确认）：

```sh
/Users/shizhu/.mirasim/bin/mirasim ui-cli call installPlugin --args '{"source":"/Users/shizhu/Projects/jot-memos-mira/dist-plugin"}'
```

### 上架 Mira 市场

1. 在 GitHub 建公开仓库并推上去（仓库根目录即有 `plugin.json`）。
2. 加仓库 topic：`mira-plugin`。
3. 打与 `plugin.json` 版本一致的 tag 并推送：`git tag v0.1.1 && git push origin v0.1.1`。
4. 提交给市场读取：`~/.mirasim/bin/mirasim-publish plugin submit`。
5. 用 `~/.mirasim/bin/mirasim-publish plugin status` 跟进结果（没有通知，人工审核，无自动通过）。

只读取最新版本 tag；版本号遵循 semver（修复升 patch、新功能升 minor、不兼容升 major），真源是 `plugin.json` 的 `version`，发版时同步 `package.json` 与页面内 `VERSION`。日常开发不改版本、不打 tag。

## 怎么用

- **记一条**：收件箱顶栏的「记一条」按钮 → 弹层里写 → Enter。或者打开「小记」面板（右侧栏 应用 › 插件页面，或 ⌘K 搜「小记」）在顶部输入框记。
- **管小记**：标签芯片筛选；标签栏右侧下拉箭头里可以管理标签，支持重命名（同步改所有小记）和删除（从所有小记正文移除标签，保留小记）；放大镜搜索，卡片右下角直接置顶 / 归档 / 发送智能体，「⋯」悬停或点击展开编辑 / 分享 / 删除，也可双击卡片直接编辑。
- **发给智能体**：先打开和某个智能体的会话，再从右侧栏「应用」打开「小记」。单条发送：鼠标移到卡片上，点卡片操作里的「发送智能体」图标即可；多条发送：点标题栏的「发给智能体」，勾选一条或多条后点底部「发给智能体（N 条）」。只能发给当前会话绑定的智能体，不能挑 bot；首次使用需要确认一次 `session:prompt` 授权。不在会话里打开时，「小记」就是普通管理面板，不显示发送按钮。
- **设置**：点小记面板右上角「⋯ › 设置」，或从 Mira 的插件设置页（设置 › 插件 › 小记 › 设置）进入；两处读写同一份 `jot-memos:settings`，改语言、默认展示、分享模板和导出导入备份都会同步。
- **备份**：在面板「⋯ › 设置」或 Mira 插件设置页导出 JSON / Markdown；导入时自动跳过重复（同正文同时间）。没有小记时不会标记为已备份。

## 数据模型

全部通过页面 SDK 的 `space.storage`（本机、按插件隔离的 KV 存储）：

| key | 值 |
|---|---|
| `jot-memos:memo:<id>` | `{ id, createdMs, body, pinned, archived }` 每条一个 key |
| `jot-memos:settings` | `{ language, defaultFullText, shareTemplate, lastBackupAt, backupSnoozedUntil }` |
| `jot-memos:draft` | 面板输入框草稿（与弹层分开，互不覆盖） |
| `jot-memos:draft:capture` | 收件箱顶栏弹层的草稿 |

`#标签` 不单独存，读取时从 `body` 解析。

## 与 Obsidian 版的差异

| 能力 | Obsidian jot-memos | Mira 版 |
|---|---|---|
| 存储 | Vault 里每条一个 `.md` 文件 | `space.storage` KV，可在设置页导出 JSON / Markdown 备份 |
| 入口 | 侧栏 ItemView + 全局速记弹窗 + 热键 | 收件箱顶栏 slot 弹层 + 独立面板页（可钉右侧栏） |
| `[[双链]]` | 支持 | 不支持（Mira 无 Vault 概念） |
| 在主编辑区打开 | 支持 | 不支持 |
| 任务复选框 / 标签 / 搜索 / 置顶 / 归档 / 分享图 | 支持 | 支持 |
| 发给智能体 | 无 | 同一个面板在会话内多一个发送模式，勾选小记发到当前会话（`session:prompt`） |
| 权限 | — | 仅 `session:prompt`（仅在使用发给智能体时需要授权） |

## 开发

```sh
P=~/.mirasim/bin/mirasim-publish
$P plugin check .    # 校验 manifest、打包页面
$P plugin dev .      # 热挂载到本机 Mira（约 0.3s 自动重载）
```

页面是自包含 HTML（样式与脚本内联，无 CDN、无外链资源）；改 `pro.mira/ui/*.html` 即改即生效。`tests/test-pages.py` 用无头 Chrome + 桩 `space` 跑功能回归（需本机 Chrome）。

## 目录

```text
plugin.json                  Mira 插件清单（name=jot-memos，含 pro.mira 扩展）
pro.mira/icon.png           插件卡片与市场图标
pro.mira/ui/app.html         小记面板（卡片流 / 分享图 / 编辑 / 卡片菜单）
pro.mira/ui/capture.html     收件箱顶栏弹层速记
pro.mira/ui/settings.html    设置与数据备份
docs/PRD.md                  产品需求与边界
tests/test-pages.py          无头浏览器功能测试（含会话发送/未绑定/超限/权限错误）
```

## License

MIT