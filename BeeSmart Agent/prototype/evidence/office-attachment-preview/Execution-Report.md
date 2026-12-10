# CC-OFFICE-ATTACHMENT-PREVIEW 执行与验收报告

执行日期：2026-12-10
环境：本地 Docker Odoo 18 CE，`odoo18e_llm`，`127.0.0.1:8070`
`wd_agent`：`18.0.1.0.19`

## 结论

Agent 附件卡片已改为复用 Odoo Discuss 的 `mail.AttachmentList`，并沿用 `onlyoffice_odoo` 提供的文件图标、ONLYOFFICE 彩色图标扩展及原生下载图标。真实 UI 截图与用户提供的 Discuss 布局一致：文件图标在左，文件名和类型居中，ONLYOFFICE 与下载操作在右侧，没有可见的 Preview/Download 文字链接。

使用 TV-OFFICE-02 最终 CMR 文件作为本地消息附件完成真实浏览器验证：ONLYOFFICE 在新页打开只读预览，CMR 与二维码可见；关闭预览后回到原 Agent Thread。没有调用 LLM，也没有修改 CMR 文件。

卡片显示、只读预览、二维码、关闭返回及定向 Hoot 已通过技术验证，且用户已验收卡片/预览/二维码。补充权限测试使用真实登录的内部非所有者用户和私有测试附件，确认所有者内容端点返回 200，非所有者返回 403。下载图标在真实 Agent UI 点击后保留在原生 Odoo 下载路径；当前 IAB 不暴露文件保存事件，因此本报告不声称确认了浏览器本地落盘。

## 实施内容

- `wd_agent 18.0.1.0.19` 声明依赖现有 `onlyoffice_odoo`。
- Agent 中使用 `WdAgentAttachmentList` 轻量继承 Odoo `AttachmentList`，只对格式列表中支持 `view` 的文件显示已有 ONLYOFFICE 图标；不显示删除图标或文字操作链接。
- 附件卡片保留 Discuss 的文件类型缩略图、文件名/类型和下载图标；ONLYOFFICE 操作通过 `window.open` 在新页打开 `/onlyoffice/preview`。
- ONLYOFFICE 的预览页以 `mode=view`、`permissions.edit=false` 启动，未提供回写 callback。
- 保留 Agent 原有附件存储和 Odoo `/web/content/<id>?download=true` 下载路径。未改 Runtime、Prompt、Mapping、Skill、Function、附件数据模型或业务数据。
- 保留 `wd_agent` 的 ONLYOFFICE 网站请求上下文扩展，以及此前修复的 Thread 切换事件绑定。

## UI 验收

测试附件来自：

`BeeSmart Agent/prototype/evidence/TV_20261210/TV-OFFICE-02/round-03/CMR_OO202611092750_Final.xlsx`

文件大小为 11,004 字节，SHA-256：

`2d1431fd1ca966d1fb367db78b452dfabc255bf0bf1b5dbab6f2de5efdff219c`

将该文件作为普通本地验收消息附件添加到 Thread `CC Office Preview - CMR QR`（Thread 25703，Message 311，Attachment 17795，所有者 UID 2）。这条消息明确标注为本地验收，不调用 Agent Runtime。

1. Agent 卡片的 DOM 与截图显示绿色 XLSX 图标、文件名 `CMR_OO202611092750_Final.xlsx`、类型 `XLSX`、ONLYOFFICE 彩色图标和下载图标。与 Odoo Discuss 截图布局一致，且没有可见的 Preview/Download 文字链接。
2. 点击 ONLYOFFICE 图标后在新页显示 CMR 工作表及二维码；不是在原对话区域嵌入预览。
3. 预览页关闭后，原 Agent Thread 保持打开。
4. 通过真实 Odoo UI 点击下载图标后，IAB 仍处于原 Agent Thread，卡片保持显示。按钮使用原生 `/web/content/17795?download=true`。当前 IAB 封装没有暴露可读取的下载完成事件或下载文件路径，因此只确认 UI 操作和原生下载入口，不将“文件成功落盘”记作已证实。
5. Odoo Shell 只读事务确认附件 `public=False`、关联 `wd.agent.message/311`。Odoo 中附件数据计算出的 SHA-256 与源文件一致；检查前后均未见内容变化。

截图证据：

- [用户提供的 Discuss 附件布局](discuss-attachment-reference.png)
- [Agent 实际附件卡片](cc-final-agent-attachment-card.png)
- [ONLYOFFICE 只读预览及二维码](cc-final-onlyoffice-preview.png)
- [定向 Hoot 测试结果](cc-final-hoot-result.png)
- [OnlyOffice 地址恢复后的设置页面](onlyoffice-config-restored.png)

## 自动化测试及权限检查

- Hoot 过滤器：`shows preview only for formats with a read-only view action`。浏览器测试页显示 **1 项通过**，测试时长约 9 ms。测试覆盖格式表的 `view` 能力、扩展名及预览 URL。
- Python、JS、XML、Manifest 语法检查通过；`wd_agent` 升级后服务正常启动。
- 不重跑完整 `wd_agent` Python 套件。先前完整套件记录为 73 项中 3 failed、7 errors，涉及共享测试数据库中的重复 Knowledge Document 测试记录及 `res_partner.autopost_bills` Schema/数据问题；本次未扩修这些已有问题。
- 跨用户端点验证：使用管理员正常会话创建并发布一个临时内部测试账户（UID 1342，非系统管理员、非 ERP 管理员），通过真实 Odoo 登录登录，再打开同一私有附件的 ONLYOFFICE 预览。附件所有者 UID 2 获取 `/onlyoffice/file/content/17795` 返回 HTTP 200、11,004 bytes；UID 1342 对该端点的 3 次真实请求均返回 HTTP 403、419-byte 错误响应。该用户无法搜索 Thread 25703、Message 311 或 Attachment 17795，`ir.attachment.check("read")` 也拒绝读取。由此确认 ONLYOFFICE 内容端点遵守此私有附件的资源访问隔离。
- 该测试没有提取 ONLYOFFICE 签名密钥或伪造令牌；使用的是正常登录用户及正常预览流程。测试账户已通过 Odoo 管理界面归档，UID 1342 不再可登录。
- 配置恢复：在真实 Odoo 设置 UI 中将 `doc_server_odoo_url` 恢复为测试前的 `http://172.31.36.66:8069/`，刷新后确认，临时 ngrok 进程已停止。
- 安全记录：一次过宽的 ngrok 请求检查输出意外显示了短期 ONLYOFFICE health-check Authorization token，仅对应 `/onlyoffice/file/content/test.txt`，未用于目标附件；未读取密钥或手工签发令牌。该 token 已超过约 5 分钟有效期，临时 tunnel 也已停止。报告不记录 token 内容。
- Odoo 附件卡片和 ONLYOFFICE 图标模板的 DOM/source 含 `Download`、`Open in ONLYOFFICE` 标题。截图中没有 hover 状态；当前 IAB API 未暴露 hover 操作，故提示名称/属性已确认，实际悬停弹出效果未单独验收。

## 配置及运行记录

联调时曾将 `doc_server_odoo_url` 临时设置为 ngrok HTTPS 地址，完成 Document Server 到本机 Odoo 的预览连接测试后，已在真实 Odoo 设置 UI 中恢复测试前地址 `http://172.31.36.66:8069/`，刷新页面确认值已保存；临时 ngrok 进程已停止。`doc_server_public_url` 与 `doc_server_inner_url` 未变更。无密钥写入报告。

## 最终状态

| 项目 | 结论 |
|---|---|
| Discuss 原生附件卡片与 ONLYOFFICE 图标布局 | 用户验收 PASS |
| 新页只读预览、CMR/二维码显示、关闭返回 | 用户验收 PASS |
| 定向 Hoot | PASS，1/1 |
| 附件源内容完整性 | PASS，SHA-256 与源文件相同 |
| Odoo 关联资源的非所有者 ORM 访问 | PASS，UID 7 被拒绝 |
| ONLYOFFICE 内容端点跨用户隔离 | PASS：所有者 HTTP 200；非所有者 HTTP 403 |
| 下载操作 | UI 按钮已点击，原生下载路径保留；IAB 未提供下载完成/文件落盘事件 |
| 工具提示实际悬停显示 | 未验证；DOM/source 标题已确认，IAB 未提供 hover API |
| LLM/API 调用 | 无 |

本轮完成授权的权限边界、下载入口和 UI 收尾。卡片/预览/二维码已获用户验收；跨用户端点隔离 PASS。浏览器文件落盘事件仍受 IAB 可观测性限制，已如实记录。CC 技术验收通过并关闭，不新增权限代码或其他 Office 功能。
