# CC-OFFICE-ATTACHMENT-PREVIEW v0.1

| 属性 | 内容 |
|---|---|
| 状态 | **已关闭 — 技术验收 PASS**。用户已验收卡片 UI、ONLYOFFICE 预览及二维码；内容端点跨用户隔离验证 PASS |
| 日期 | 2026-12-10 |
| 目标模块 | `wd_agent`；复用本地 `onlyoffice_odoo` |
| 验证环境 | 本地 Docker Odoo 18 CE |

## 1. 目标

在 BeeSmart Agent 对话中复用 Odoo Discuss 的原生附件卡片及 `onlyoffice_odoo` 附件扩展，为受支持的 Office 附件提供图标式预览和下载操作。预览在新页以只读方式打开；关闭后用户可返回原对话。

本 CC 的范围由用户本轮明确授权。它只覆盖 Office 附件只读预览接入，不建设 Office 生成、编辑、转换或通用文件预览功能，不改变 `wd_agent` 现有附件生成、存储和权限机制。

## 2. 源码审查结论

- Odoo `mail.AttachmentList` 已提供 Discuss 附件卡片、文件类型缩略图、文件名/类型和下载操作；`onlyoffice_odoo` 5.3.0 通过模板扩展给该组件增加 ONLYOFFICE 彩色图标及提示。
- ONLYOFFICE 已提供 Office 格式表和 `/onlyoffice/preview` 路由。Agent 复用附件卡片扩展及只读预览路由，不另建附件卡片或预览引擎。
- 预览路由配置 `editorConfig.mode = "view"` 和 `document.permissions.edit = false`，不会配置可写回调。
- Odoo `ir.attachment.check("read")` 会检查附件所关联资源权限；ONLYOFFICE 内容路由当前调用 `validate_access()` 与通用 `has_access("read")`。本次通过真实登录的所有者和非所有者会话，对同一私有消息附件执行端到端检查：所有者取回内容成功，非所有者被拒绝。
- `wd_agent` 已将生成文件保存为非公开 `ir.attachment`，并在消息中关联；对话 UI 当前只渲染下载链接。
- 本次复用 Odoo 原生 `AttachmentList`，只对格式表支持 `view` 的附件显示现有 ONLYOFFICE 图标，并将其操作路由至只读预览新页；下载仍由原生组件提供。

## 3. 实施范围

1. 声明 `wd_agent` 对 `onlyoffice_odoo` 的 Odoo 模块依赖，确保 ONLYOFFICE 前端资源及路由可用。
2. 用 `WdAgentAttachmentList` 轻量继承 Odoo `AttachmentList`，提供 ONLYOFFICE 支持格式列表和预览方法；不显示删除入口，不增加 Preview/Download 文本链接。
3. 保持 `onlyoffice_odoo` 的彩色图标、Odoo 原生文件类型缩略图/名称/类型及下载按钮；ONLYOFFICE 点击使用 `window.open(..., "_blank")` 指向现有 `/onlyoffice/preview` 只读路由。
4. 保留既有 `wd_agent` Controller 扩展，为预览模板启用网站请求上下文；不重写预览 Controller 或附件内容路由。
5. 更新本 CC、SRS 补充项及验收报告，记录本地/生产配置差异和实际权限验证边界。
6. 修复一个阻断旧 Agent Thread 切换的模板事件绑定缺陷：显式通过组件实例调用 `selectThread`。该修改只影响会话导航，不涉及 Runtime 或任务执行。

不修改 `onlyoffice_odoo` 被 `.gitignore` 排除的第三方源码，不修改 Runtime、生成链路、Prompt、Mapping、Skill、Function、业务附件 ACL、附件存储或数据模型。

## 4. 架构原则对照

以下对照依据归档索引中的《ERP Agent 架构设计思想 V1.2》《ERP Agent 建设与验证指南 V1.1》《ERP Agent 负向架构设计原则 V1.3》。

| 原则 | 判断 | 依据 |
|---|---|---|
| NP-07，不建设过度知识/管理平台 | 符合 | 只接入已有 Odoo 模块，不增加管理平台。 |
| NP-10，不重复建设 ORM/数据库能力 | 符合 | 复用 Odoo `ir.attachment`、`mail.AttachmentList` 及 ONLYOFFICE 扩展。 |
| NP-15/16，保留用户判断及必要权限安全 | 符合 | 所有者内容端点请求为 HTTP 200；正常登录的非所有者内部测试用户对同一私有附件的内容端点请求为 HTTP 403。没有提取签名密钥、伪造令牌或改动权限代码。 |
| NP-19，不重复建设 ERP 结果交付能力 | 符合 | 直接复用 ONLYOFFICE 预览组件和 Odoo 下载入口。 |
| NP-20，不强制任务走统一链路 | 符合 | 只扩展已有 Office 附件的 UI 入口，不改变 Agent 任务执行路径。 |
| NP-21/24，不因单次失败扩展功能、不重复验证已成立能力 | 符合 | 验证仅覆盖本次 UI 接入；ONLYOFFICE 自身已有逻辑按调用结果检查，不重建。 |
| NP-26/27，限制范围且不把评审变成运行时门禁 | 符合 | 用户明确授权此窄范围功能；CC 及验收要求仅用于开发交付。 |
| NP-33，先正确使用原生组件 | 符合 | 复用 `mail.AttachmentList`、`onlyoffice_odoo` 图标模板扩展及 `/onlyoffice/preview` 只读路由。 |

例外：该功能不在冻结 SRS v1.0 当时的 Office 实施范围中；本 CC 仅凭用户本轮明确授权落实附件预览，不扩展为 Office Engine 或生成/编辑产品能力。

## 5. L1 自动化验证

- 运行附件格式判断的 Hoot 定向测试及必要语法检查。
- 检查模块依赖声明、资产导入、QWeb 附件按钮条件及 URL 传递。
- 覆盖格式能力判定：ONLYOFFICE 格式表支持 `view` 的文件显示图标；不支持的文件不显示图标；所有附件保留原生下载图标。
- 对比预览请求路径及 ONLYOFFICE 预览配置，确认只读模式、不可编辑且不配置回写回调。
- 验证现有 Agent 附件创建/下载路径未改变。

### 实际结果

- Hoot 定向测试 `shows preview only for formats with a read-only view action` 通过：1 项，约 9 ms。Python、Manifest、XML 与 JS 语法检查及模块升级通过。
- 先前一次完整 `wd_agent` Odoo 测试套件共 73 项，结果为 3 failed、7 errors，涉及共享数据库中的重复 Knowledge Document 测试数据及 `res_partner.autopost_bills` Schema/数据问题。本轮未重跑完整套件，不将这些历史问题归因于本次改动，也不宣称完整 L1 套件通过。
- 本次未重跑完整 Odoo Python 测试套件；已知先前完整套件包含共享数据库重复测试数据与 Schema 错误，不将其归因于本次改动，也不声明全套通过。

## 6. L2 组件集成与真实 UI 验收

1. 在真实 Docker Odoo Agent UI 将最终 TV-OFFICE-02 CMR XLSX 作为普通消息附件展示，不调用 LLM。
2. 对照真实 Discuss 附件卡片截图核对文件类型图标、文件名/类型、ONLYOFFICE 彩色图标和下载图标；确认无可见 Preview/Download 文本链接。
3. 点击 ONLYOFFICE 图标，在新页显示 CMR 和二维码；关闭后确认原 Thread 仍在。
4. 通过真实 Odoo UI 点击下载按钮，确认仍使用 Odoo 原生下载路由且对话卡片保持显示；IAB 未暴露下载完成/本地文件保存事件，报告如实记录该证据边界。
5. 使用正常登录的内部非所有者测试用户，通过 ONLYOFFICE 页面访问同一私有附件内容端点；确认端点拒绝读取。使用只读 Odoo Shell 检查资源隔离及附件哈希；不读取签名密钥、不伪造令牌。
6. 恢复 ONLYOFFICE 地址配置、停止临时 ngrok 隧道并归档临时测试用户；保留截图、Hoot 结果和脱敏配置证据。

业务内容正确性不纳入 Runtime 校验；本次只验收预览技术能力、界面操作和附件只读边界。

### 实际结果

- `wd_agent` 已升级至 `18.0.1.0.19`；本地 Docker Odoo `127.0.0.1:8070` 正常。
- 用 TV-OFFICE-02 最终文件创建本地验收消息附件，不执行 LLM。Agent Thread `CC Office Preview - CMR QR`（25703）、Message 311、Attachment 17795，所有者 UID 2。
- Agent UI 卡片复用 Odoo `AttachmentList` 和 ONLYOFFICE 扩展：左侧 XLSX 绿色文件图标，中间文件名及类型，右侧彩色 ONLYOFFICE 图标与下载图标；无可见 Preview/Download 文字链接。DOM/source 含 `Open in ONLYOFFICE` 与 `Download` 提示名称。
- 点击 ONLYOFFICE 图标后在新页打开 `/onlyoffice/preview`，实际显示 CMR 和二维码；预览配置为 `mode=view`、`permissions.edit=false`、无 callback。关闭该页后原 Agent Thread 保持打开。
- 点击下载按钮后 IAB 仍停留在 Agent Thread，卡片仍可见；控件使用 Odoo 原生 `/web/content/<id>?download=true`。当前 IAB 接口未提供可记录的下载完成事件或目标文件路径，因此验收记录确认 UI 操作及原生下载入口可用，但不声称验证了浏览器已将文件落盘。
- Odoo 只读事务确认附件 `public=False`、关联 `wd.agent.message/311`、大小 11,004 字节；附件 SHA-256 `2d1431fd1ca966d1fb367db78b452dfabc255bf0bf1b5dbab6f2de5efdff219c` 与 TV 最终文件一致。预览前后内容未变。
- 所有者 UID 2 在真实 UI 的 ONLYOFFICE 预览成功，内容端点返回 HTTP 200 / 11,004 bytes。为权限测试创建的正常登录内部用户 UID 1342（非系统管理员、非 ERP 管理员）打开同一私有附件的 ONLYOFFICE 页面后，内容端点三次实际请求均返回 HTTP 403（响应体 419 bytes）；其 Odoo 消息/附件搜索结果不可见，`ir.attachment.check("read")` 也拒绝访问。
- 权限测试仅使用正常登录的 Odoo 用户及系统生成的真实预览访问流程；未读取签名密钥、未伪造令牌、未修改权限代码。结果证明本次私有附件的跨用户内容端点隔离。
- 清理：Odoo 设置中的临时 ngrok Odoo 地址已恢复为测试前值 `http://172.31.36.66:8069/` 并经 UI 刷新确认；临时 ngrok 已停止；临时用户 UID 1342 已归档。
- 诊断期间曾在一次过宽的 ngrok 检查输出中意外显示一个短期 ONLYOFFICE health-check Authorization token（仅对应 `/onlyoffice/file/content/test.txt`，没有用于目标附件）。未读取签名密钥或手工伪造令牌。该 token 已在约 5 分钟有效期后过期，临时 tunnel 已停止；报告不记录 token 内容。
- 当前 CMR 文件已作为 Agent 对话附件完成预览验证，补齐此前缺失的精确场景；早期其他 CMR 附件的截图保留为历史证据。

## 7. 开发与生产配置边界

- 本地 Docker 开发：ONLYOFFICE Document Server 必须能访问 Odoo 附件下载 URL。优先复用已有 Document Server；如本地地址不可达，开发联调可临时使用 ngrok HTTPS，并通过 ONLYOFFICE 原生 Odoo URL 配置项提供可访问地址。
- 生产环境：使用稳定的 HTTPS Odoo 公网/内网可达地址及正式 Document Server 地址；不依赖 ngrok。JWT/访问密钥仅配置在 Odoo 原有设置中，不写入源码、文档或日志。
- Document Server 经 ONLYOFFICE 内容路由读取附件；本次已用同一私有附件验证所有者 HTTP 200、非所有者 HTTP 403，不以 UI 登录或附件搜索隔离代替端点结果。

## 8. 交付物及退出条件

- 本 CC 文档及最小源码修改。
- 自动化测试结果与模块升级记录。
- Docker/ONLYOFFICE/必要 ngrok 的实际配置说明（脱敏）。
- 真实 UI 截图、最终文件哈希、定向 Hoot 结果及配置恢复证据。
- 未能完成的项逐条标记原因，不以导航成功、模块安装成功或后端测试替代真实 UI 验收。

## 8.1 最终结论

- 附件卡片复用及视觉布局：**PASS，用户验收通过**。
- 只读新页预览、二维码显示、关闭返回：**PASS，用户验收通过**。
- 定向 Hoot 测试：**PASS（1/1）**。
- 下载控件和原生下载 URL：**真实 UI 已点击，原生路由及卡片状态确认；浏览器本地文件落盘事件未采集**。
- ONLYOFFICE 内容端点权限：**PASS：所有者 HTTP 200，非所有者 HTTP 403**。
- 完整 `wd_agent` Python 套件：沿用先前 73 项中 3 failed、7 errors 的记录，未宣称全绿。

本 CC 已按授权范围验收并关闭；不新增权限修复或其他 Office 功能。

完成上述范围后停止，不自动新增 Office 功能或执行其他产品验证。
