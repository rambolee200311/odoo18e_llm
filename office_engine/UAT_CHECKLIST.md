# Office Engine M2 业务用户 UAT 清单

版本：1.0
适用：Odoo 18 CE 非生产环境

每条结果标记 PASS、FAIL、BLOCKED 或 NOT RUN。记录 Thread、Tool Call、Candidate/Version、Revision、SHA 和附件证据。Mock、TransactionCase、真实 Provider、真实 UI 结果必须分层；不得用一种层级冒充另一种。

## 1. UAT 准备

- [ ] 目标数据库、Odoo 实例、filestore、代码发布号及运行 Python 已确认。
- [ ] office_engine_odoo、office_engine_m2、LLM Thread/Tool/OpenAI 依赖已安装并在目标数据库更新。
- [ ] requirements-office-engine.txt 已安装；pip check 通过；Odoo 进程使用同一个 venv。
- [ ] 用普通业务测试用户验证，而不只使用 Administrator；确认其用户、公司、Discuss/Thread 和业务记录权限。
- [ ] Thread 中可以调用 office；需要 Odoo 数据时也能调用 odoo_record_retriever。
- [ ] Provider/Model 已由管理员配置；API Key 不出现在文档、聊天 Prompt、截图或日志中。
- [ ] 如执行真实 Provider 测试，管理员已确认非生产目标、数据外发范围、服务端开关、账户能力和预算。未批准时 dispatch 保持关闭，真实调用标为 NOT RUN。
- [ ] 使用合成数据，或仅使用获准发送的数据；不得修改 Odoo 业务记录。
- [ ] 升级前数据库及匹配 filestore 备份已确认，证据保存位置已准备好。

## 2. 安装 Smoke Test

| ID | 检查 | 预期 | 结果/证据 |
|---|---|---|---|
| S-01 | 登录目标 Odoo，打开 Discuss | 用户、公司、数据库环境正确 | |
| S-02 | 新建/打开 Office Thread | Route B 可用，office Tool 可见；取数时 Retriever 可见 | |
| S-03 | 普通对话 | 普通 LLM Chat Completions 正常，不受 Responses 文件路径影响 | |
| S-04 | 核对 Provider dispatch | False 时不能发真实文件请求；获批 UAT 才设 True 并确认服务重载 | |
| S-05 | 查看日志 | 无模块依赖、ImportError、Registry、数据库错误；无密钥 | |

## 3. UAT-01 无模板创建 XLSX

在新 Thread 不上传文件，以自然语言请求创建，例如：

> 创建一个名为 UAT_Items.xlsx 的工作簿，包含 Items 工作表及 Item、Quantity 两列表头，加入两条合成数据 Item A / 2、Item B / 5，并交付到当前 Thread。不要读取或修改任何 Odoo 业务数据。

- [ ] 实际调用 office(action=create)，不是只返回 CSV/Markdown 文本。
- [ ] 获批真实 HVR 使用 Responses API + Hosted Code Interpreter，并收到实际 XLSX 字节；未获批则标 NOT RUN，不能用 Mock 代替。
- [ ] 没有伪造源附件、input SHA 或 parent version。
- [ ] 技术检查通过后登记 V1/Current、Last Valid、Revision=1，并附到当前 Thread。
- [ ] VERIFIED/PARTIALLY_VERIFIED 如实呈现；Partial 的未知范围随交付说明。
- [ ] 下载文件 SHA 与登记 SHA 相同；ZIP 和独立 XLSX 回读通过；工作表/字段/合成数据符合指令。
- [ ] 本场景未调用 Retriever，Odoo 业务数据未变化。

状态：__________  Thread：__________  Session/V1：__________  Revision：__________  SHA：__________  附件：__________

## 4. UAT-02 Odoo Retriever 查询

使用当前用户有权读取的测试记录及最少必要字段。任何真实业务数据外发先取得适用授权。

- [ ] Agent 实际调用 odoo_record_retriever；记录 model、domain、fields、limit/offset 和分页状态。
- [ ] 返回稳定记录 ID，字段值和类型符合 Odoo 数据。
- [ ] ACL、Record Rules 和多公司规则有效；无权用户不会获得记录内容。
- [ ] Retriever 只读；查询前后业务记录值不变。
- [ ] 空结果如实呈现，不编造记录、不复用旧授权结果。
- [ ] 分页未完成或查询失败时，Agent 不声称结果完整。
- [ ] 将结果发送给 Provider 前，已确认其处于本次批准的外发数据范围。

状态：__________  Thread：__________  Tool Call：__________  记录数/标识：__________  权限证据：__________

## 5. UAT-03 同一 Thread 连续编辑

对 UAT-01 已登记 Current 在同一 Thread 发出修改请求，例如：

> 在刚才创建的工作簿中将 Item A 的 Quantity 从 2 改为 3，保持其余内容不变，请生成 Candidate 让我审阅。

- [ ] office(action=edit) 使用服务端找到的 Accepted Current 真实字节，不要求重新上传。
- [ ] Provider 输入 SHA 等于 Current 输出 SHA。
- [ ] Candidate 内容正确，文件可下载/回读；记录 Candidate ID、父版本、Revision、SHA。
- [ ] Candidate 生成后 Current/Last Valid/Revision 不变。
- [ ] 用户可查看 Candidate 及验证等级/未知项。
- [ ] 用户 Accept 后，受控服务推进 Current/Last Valid/Revision；原验证等级不提升。
- [ ] 下一轮基于新 Current 的实际字节，前轮修改保留。
- [ ] Office 流程未修改 Odoo 业务记录。

状态：__________  父版本：__________  Candidate：__________  Accept：__________  新 Current：__________

## 6. UAT-04 Accept、Reject 与失败保护

### Accept / Reject

- [ ] 用户在 Thread 中明确接受正确 Candidate；服务端绑定真实用户、Thread、Candidate 和源版本。
- [ ] Accept 后 Current、Last Valid、Revision 一致推进；PARTIALLY_VERIFIED 不被提升为 VERIFIED。
- [ ] 另一个 Candidate 被用户拒绝；Current、Last Valid、Revision 保持不变。
- [ ] Reject 后仍可基于原 Accepted Current 继续编辑。

### 异常

- [ ] FAILED、损坏或不安全文件不能 Accept。
- [ ] 父版本过期的 Candidate 被拒绝，不覆盖新 Current。
- [ ] dispatch=False 不发 Provider 请求，不产生伪造 Candidate/Current。
- [ ] Timeout/未知 Provider 结果不自动重试，不声称成功。
- [ ] Provider 未返回唯一可下载 XLSX 时不推进版本。
- [ ] 撤销记录/附件权限后不能继续读旧授权数据或附件。

状态：__________  Reject Candidate：__________  Current：__________  Revision：__________  证据：__________

## 7. UAT-05 Finalize、附件卡和下载

- [ ] 用户要求正式交付 Accepted Current；Finalize 不重复要求 Accept。
- [ ] office(action=finalize) 交付已接受字节，不再调用 Provider，不改变版本。
- [ ] Discuss 当前 Thread 出现可访问附件卡。
- [ ] 授权用户可通过 Odoo 下载控制器下载；无权用户不可读附件。
- [ ] 下载 SHA 与 Accepted Current 和 Finalize 结果一致。
- [ ] 独立打开文件，确认最终内容及多轮编辑都保留。
- [ ] 同一版本重复 Finalize 不无故创建重复附件副本。

状态：__________  版本：__________  Revision：__________  下载 HTTP：__________  SHA：__________

## 8. UAT-06 M1 兼容和安全边界

- [ ] M1 上传文件、Mapping、repeat_rows 动态行、预览、确认和交付仍工作。
- [ ] M1 Session 不被路由到 Route B；原 Tool/普通 Chat 行为兼容。
- [ ] 附件私有权限、Thread 所有权、公司隔离和 Retriever 权限测试通过。
- [ ] 非法格式、损坏 ZIP、超限 XLSX 被阻止且不推进 Current。
- [ ] 用户无 Thread/文件/业务模型权限时不可通过自然语言确认绕过。
- [ ] 附件发布失败时不报告成功，不破坏 Accepted Current。
- [ ] Candidate/确认绑定变化后不能重放旧版本/授权。

状态：__________  自动化回归：__________  失败与证据：__________

## 9. 证据记录

每个场景保存：

- 日期、Odoo/代码发布号、数据库环境标签、Python 和实际关键依赖版本。
- 测试用户、公司、Thread ID；不记录密码、API Key 或无关个人信息。
- 用户原始消息、Agent 回复、真实 Tool 名称/调用 ID/结果。
- Provider Request/Response 标识、Usage、耗时、清理状态；取不到则标 NOT AVAILABLE。
- Candidate、V1/V2、Current、Last Valid、Revision 及各文件 SHA。
- 下载 HTTP 状态及独立 ZIP/XLSX 回读结果。
- Mock、TransactionCase、真实 Provider 和真实 UI 证据分别标注。
- 首次失败日志不得覆盖；修复复测单独记录。

## 10. UAT 准入与结果

准入至少要求：模块升级成功、依赖检查通过、Registry 正常、Smoke Test 适用项通过、真实 Thread 工具可见、测试用户权限已确认、数据范围/Provider 外发已授权、备份可用、Candidate/Current/下载证据可回读。

本清单通过不代表复杂 Excel 全保真或生产发布授权。Final UAT 必须准确列出未运行、失败、Partial 和环境限制。

最终结论：PASS / FAIL / BLOCKED / NOT RUN
负责人：__________  日期：__________  Evidence Index：__________
