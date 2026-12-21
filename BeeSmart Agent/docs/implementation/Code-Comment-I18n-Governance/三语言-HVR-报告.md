# wd_agent 三语言界面 HVR 报告

日期：2026-12-20  
环境：本地 Docker Odoo `http://127.0.0.1:8070`，数据库 `odoo18e_llm`，Administrator，BeeSmart Agent Chat (`/odoo/action-969`)。不是生产环境。

补充巡检日期：2026-12-21。使用同一 Administrator 会话和现有 8070 实例，依次核对 Analytics、My Skills、Knowledge Catalog、Knowledge Transfer 导入向导、Business API Registry、Object Access Rights、Settings 的 BeeSmart Agent 页签，以及既有 Dataset List View。语言偏好最终恢复为 English (US)。

## 操作与结果

在同一个 Administrator 会话中依次将用户语言切换为 English (US)、简体中文、Dutch / Nederlands，并检查渲染后的页面和可访问性树。检查覆盖导航菜单、顶部操作、线程区、Create Skill/公共草稿按钮、知识模式选项、输入框占位文字、附件按钮、发送提示和发送按钮。

| 语言 | 页面实测文案 | 结果 |
|---|---|---|
| English (US) | Agent Chat、Analytics、My Skills、Knowledge Catalog、Create Skill、Create Public Draft、Business Skills、Auto、Attach files、Send | PASS |
| 简体中文 (`zh_CN`) | Agent 对话、分析、我的 Skills、知识目录、创建 Skill、创建公共草稿、业务 Skills、自动、附加文件、发送 | PASS |
| 荷兰语 (`nl_NL`) | Agent-chat、Analyses、Mijn Skills、Kenniscatalogus、Skill maken、Openbaar concept maken、Zakelijke Skills、Automatisch、Voeg bestanden toe、Verzenden | PASS |

每种语言均使用实际浏览器 viewport 检查：菜单及 Composer 文案可见，输入框提示与动作标签完整，页面布局未出现本次翻译导致的明显截断或错位。已存在的会话标题、用户消息、Agent 回复是业务数据而非 UI 固定文本，保持创建时的语言；它们未被重写或动态翻译。

## 管理及数据页面补充矩阵

| 页面 | English | 简体中文 | Nederlands | 现场观察 |
|---|---|---|---|---|
| Analytics | PASS | PASS | PASS | 页面标题、筛选条件、统计标签和导航均随用户语言切换。 |
| My Skills | PASS | PASS | PASS | 列表标题、字段和搜索占位文字可见；Skill 名称和版本内容属于知识数据。 |
| Knowledge Catalog | PASS | PASS | PASS | 列表、当前版本及 Markdown 正文区域可打开；Markdown 正文保持原业务知识语言。 |
| Knowledge Transfer 导入/导出向导 | PASS | PASS | PASS | `.61` 收尾后，三语言 Action 菜单、弹窗标题以及导入/导出关键字段均显示完整翻译，详见下方收尾核验。 |
| Business API Registry | PASS | PASS | PASS | API Code/技术标识保持原样；其余列表标题、模型/方法、启用和注册状态等标签随语言切换。 |
| Object Access Rights | PASS | PASS | PASS | `Technical Name` 列表/表单标签分别显示 `Technical Name`、`技术名称`、`Technische naam`；记录的技术模型值保持 `stock.picking`。 |
| Settings → BeeSmart Agent | PASS | PASS | PASS | Provider、Runtime Capabilities、Hosted Code Interpreter、Local Data Workspace 说明可读；密钥字段在浏览器证据中保持遮蔽。 |
| Dataset List View | PASS | PARTIAL | PARTIAL | 三种语言均能显示实际 Dataset 列表及可点击 URL；列标题是用户任务生成的数据字段，保留其数据原文。中文/荷兰语页面的通用 Odoo 搜索按钮仍显示英语 `Search...`，来源归属为 Odoo 通用界面，当前未修改。 |

## `.61` 收尾核验

日期：2026-12-21。使用本地 Docker Odoo `http://127.0.0.1:8070`、`odoo18e_llm` 开发库及内置浏览器，以 `lang=en_US`、`lang=zh_CN`、`lang=nl_NL` 分别读取实际页面。先执行 `wd_agent` 模块升级，再通过 Odoo 原生 `--i18n-import` 导入两份 PO；升级完成后 ORM 显示模块版本 `18.0.1.0.61`，8070 登录页 HTTP 200。没有直接操作 SQL，没有更改知识目录业务记录或 Object Access 授权。

| 页面 | English | 简体中文 | Nederlands |
|---|---|---|---|
| Knowledge Catalog Action 菜单 | Export Knowledge Package / Import Knowledge Package | 导出知识包 / 导入知识包 | Kennispakket exporteren / Kennispakket importeren |
| Knowledge Transfer 导入向导标题/字段 | Knowledge Export and Import；Knowledge Package、Summary | 知识导出与导入；知识包、摘要 | Kennis exporteren en importeren；Kennispakket、Samenvatting |
| Knowledge Transfer 导出向导标题/字段 | Knowledge Export and Import；Knowledge to Export、Download Filename、Download Package | 知识导出与导入；待导出的知识、下载文件名、下载软件包 | Kennis exporteren en importeren；Te exporteren kennis、Download bestandsnaam、Pakket downloaden |
| Object Access Rights 列表/表单字段 | Technical Name | 技术名称 | Technische naam |
| Object Access Rights 示例值 | `stock.picking` | `stock.picking` | `stock.picking` |

三个语言页面的 Knowledge Transfer 导入和导出向导均通过浏览器实际打开检查；Object Access Rights 均检查列表列头和 `stock.picking` 记录表单。UI DOM/可访问性快照及对应 ORM 翻译值一致。没有将 UI 验证报告成截图文件交付。

这里的 PARTIAL 表示实际界面存在明确的混合语言，不表示页面或数据访问失败。Business Skill、Mapping、API 定义、业务字段值及 Dataset 自定义列名属于知识/业务数据，按治理边界不做 UI 翻译。

## 界面偏好与服务恢复

验收中按 Odoo 用户 Preferences 切换语言；结束后恢复 Administrator 的 English (US) 偏好。复用原有 Odoo 容器和数据库，不创建数据库或测试环境。最终登录端点检查返回 HTTP 200。

## 证据说明

本次通过内置浏览器实际观察并核对三种语言的屏幕截图及可访问性树。当前浏览器工具将截图作为执行记录中的图像输出，不提供将截图二进制写入项目目录的接口，因此本报告保存了页面、文案和验收结果，而没有伪造本地截图文件路径。截图图像保留在本次 HVR 执行记录中。
