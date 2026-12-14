# CC-CPST-01 — Acceptance and Test Record

| 属性 | 内容 |
|---|---|
| 基线 | CC-CPST-01 v0.2 Frozen |
| 模块 | `wd_agent` |
| 数据库 | Docker Odoo 配置数据库 `odoo18e_llm` |
| 日期 | 2026-12-14 更新 |
| 状态 | **CC 已经用户批准关闭**；HVR 整体 PARTIAL（Thread B 模板保留失败，原因未定位） |

## 静态检查

| 检查 | 结果 |
|---|---|
| Python `py_compile`：Controller、Runtime、Catalog、Create Skill tests | PASS |
| JavaScript `node --check`：`wd_agent_action.js` | PASS |
| Create Skill SSE 状态分类与已持久化后 UI 导航失败行为（Node 定向行为检查） | PASS |
| XML parse：Thread OWL template、Knowledge Catalog views | PASS |
| `git diff --check` | PASS |

## Odoo 定向回归

最终执行命令：

```sh
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent --test-enable \
  --test-tags '/wd_agent:TestWdAgentCreateSkill,/wd_agent:TestWdAgentPrivateKnowledge,/wd_agent:TestWdAgentRuntimeKnowledge' \
  --stop-after-init --http-port=8092
```

执行前按项目 Docker 指南停止常驻 `odoo` 服务；one-shot 命令退出码 `0`。选择 3 个测试类，共 30 个测试方法：

- `TestWdAgentCreateSkill`：4 项。验证严格 JSON 字段契约、当前用户可见候选映射、Private Skill 创建/编辑/发布/新 Thread Resolver，以及 Mock Responses 对同一 Conversation、知识目录候选和 JSON 流隐藏行为的使用。
- `TestWdAgentPrivateKnowledge`：9 项。既有 Private Skill owner/share/record-rule、引用和发布路径回归。
- `TestWdAgentRuntimeKnowledge`：17 项。既有 Resolver、Manifest、Conversation、请求流和异常路径回归。

此前一次单独运行 Create Skill 三项测试也以退出码 `0` 完成。初次完整 `/wd_agent` 测试运行启动 108 项，最终报告 4 failures、9 errors；其中一个新测试曾错误假设普通用户可以读取已归档的公共旧版本，已改为测试 owner 可读的 Private Skill 历史版本，并在上述最终定向集合中通过。完整测试未在修正后重跑。该次全量输出还包含现有 Object Access 用例因 `wd_agent_access_model_id_unique` 数据库唯一约束发生重复 model_id 冲突；其余全量失败未在本轮逐项分类，未修改无关测试或权限代码。

测试及模块加载日志存在既有 `column.filter.field.info has no table` Registry 错误记录与 worlddepot `@api.model create` deprecation warnings；定向命令仍退出 0。此类项目范围外告警未处理。

## 本地 8070 HVR 执行补记 — 2026-12-13

原表中“真实 UI/LLM/CMR 验收 PENDING”是前置核查时的状态，现由本补记更新；历史记录保留。

- Thread 23401 不在本地 Odoo 数据库中；按后续授权在本地 Docker 8070 新建 Thread A/B，未继续 AWS 8091 或 SSH 隧道操作。
- Thread A 的五轮 CMR、Create Skill、Draft 编辑/保存/重开/Publish，以及 Thread B Manifest 对已发布 My CMR HVR v2 的加载均已通过实际 UI 操作。
- Thread B 的用户消息确实显示原始模板附件，Manifest 也正确加载 Private Skill v2 与关联知识；模型仍称没有发现模板，并交付新建布局。输出 XLSX 结构与原始模板差异明显，故模板保留要求失败。预览器停留在 Loading，QR 未独立解码。
- 七项真实模型任务分别有独立执行报告及调用链路分析，见 [本地 HVR 总报告](HVR-CPST-01-Local-8070-Execution-Report-2026-12-13.md) 和 `evidence/local-8070-tasks/`。逐次 Responses/Function/Hosted CI 详情不全的限制已在报告中明示；未推算费用。
- 2026-12-13 的 HVR 任务执行未修改产品代码、权限、Mapping、Skill 策略或模型配置；2026-12-14 的 Create Skill UI 状态修复另记于下方补充章节。未重复 Security TV。

| 本地 HVR 维度 | 当前状态 |
|---|---|
| Security | 未重验；本轮未修改权限 |
| Technical Delivery | PARTIAL；Create Skill 与版本复用链通过，Thread B 模板交付失败 |
| Knowledge Acceptance | PARTIAL；发布版本与 Manifest 通过，实际任务行为尚未完整证明 |
| Business Acceptance | DEFERRED，待用户审核业务结果 |

不把本地结果改写为全部 PASS；Thread B 不重跑，除非用户明确批准新的执行。

## 功能覆盖边界

| 验收点 | 结果 | 证据边界 |
|---|---|---|
| 专用操作使用现有 Conversation、发送完整专用指令 | PASS（Mock Runtime） | 以测试替身验证 Conversation ID、候选元数据和运行时工具过滤；没有真实模型调用。 |
| Manifest/版本和候选访问使用当前用户权限 | PASS（Odoo TransactionCase） | 测试覆盖本人 Private Skill 历史版本及无法映射的引用；不构成外部访问审计。 |
| 五类生成字段映射到现有 Document/Draft 和关系 | PASS（Odoo TransactionCase） | 使用合成 JSON，不代表模型生成质量。 |
| 用户编辑、保存、发布及新 Thread Resolver | PASS（Odoo TransactionCase） | 通过现有 ORM 生命周期和新 Thread Resolver；未做真实 UI 点击。 |
| Thread 顶部按钮渲染和 Controller/SSE 实际浏览器交互 | PASS；发现并修复 UI 状态误报 | Thread A 实际点击 Create Skill，真实 GPT-6 Luna 生成的草稿、消息、Document 1644 和 Published Version 1727 已持久化。原 UI 将持久化后的刷新/导航异常误报成创建失败。本次修正拆分持久化确认与后续 UI 操作，并以真实 SSE 分片及动作打开失败的 Node 定向检查验证；未再调用模型或重跑浏览器业务流程。 |
| 多轮 CMR 中创建、编辑、发布并在另一新 Thread 用真实 LLM 完成任务 | PARTIAL | Thread A 五轮、Skill 生命周期及 Thread B Manifest 实际运行完成；Thread B 输出未保留上传模板布局，整体 HVR 不通过。 |

## 补充验证与 Thread B 证据审查 — 2026-12-14

### Create Skill UI 状态误报

根因定位到前端 `createSkill()` 用同一个 `catch` 处理 SSE/创建请求以及 Draft 创建后的 Thread 刷新和表单导航。后端在发出 `skill_draft` 事件前已提交 Document/Version；若之后刷新或 `doAction()` 抛错，原代码仍显示“Create Skill 未完成”，与已持久化结果冲突。历史运行没有保留前端异常栈，因此不能判定当时具体失败在刷新、选中 Thread 还是打开表单；已确认的缺陷是这些提交后的 UI 步骤会被错误归类成创建失败。

修正后，前端把 SSE/持久化结果判定与刷新、打开表单分开处理。收到 `skill_draft` 事件即视为提交确认；后续刷新或打开失败只提示“草稿已创建”，不会显示创建失败。没有重复调用真实模型，也没有改动后端、权限或 Skill 数据。

定向验证通过：Node 行为检查执行实际 `createSkill()` 方法及 `_readSse()` 解析方法，覆盖 `skill_draft` 与终态组合、SSE 帧跨网络分片，以及强制 Thread 刷新、选择 Thread、打开已保存草稿分别失败的情形；所有提交后失败均保留“草稿已创建”提示并清除 busy 状态。打开本地 Odoo Hoot 页面时显示 `0 / 0`，该页面没有加载可运行测试，因此不计作 Hoot 通过，也未通过重启或模块升级加载测试。未重复真实 UI/模型业务流程。

### Thread B 文件链路证据

- Thread 35572 的 Message 1338 附件 18198 为 `CMR_A4_Template.xlsx`，大小 9,167 bytes。数据库附件 SHA-1 为 `eef11a4eee69f7c9263dc174eb821e181d745754`；从 Odoo 读取附件原始字节所得 SHA-256 `11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1`，与本地源模板字节一致。
- 本次读取到的 Odoo Runtime 日志显示该 Run 的六个 Responses 请求均以 `gpt-6-luna` 完成；六个请求开始事件均含 Provider `file_ids` 字段，但 ID 被运行时日志脱敏。首个 Hosted Code Interpreter 日志出现源模板文件名；最终 Response 有 XLSX 读取调用。可见 CI 调用均完成，未发现文件不存在、工作簿读取异常或 traceback。
- 日志没有保留 `files.create` 响应详情、Provider 文件 ID 的可核对值、完整 CI 输入/输出文本，不能证明 Hosted CI 中被读取工作簿的字节哈希等同于数据库附件，也不能完整重建文件如何被识别并作为最终输出底稿。Provider/CI 日志中没有证据支持“上传或交接已失败”的断言，也没有足够证据证明整条文件访问语义正确。
- Thread B 最终交付仍使用重建布局，未保留源模板结构。由此确认验收结果失败，但不能将根因归属为 CC-CPST-01 附件上传、Provider 传递或 Hosted CI 读取实现缺陷。该项以 **Office 文件交付遗留** 单独登记，根因未确定；未改相关代码、未重跑模型。

详细逐次调用证据见 [Thread B 执行报告补记](evidence/local-8070-tasks/HVR-CPST-01-Local-07-Thread-B-Execution-Report-2026-12-13.md#2026-12-14-日志与附件链路补记) 和 [Office 文件交付遗留登记](Office-File-Delivery-Residual-CC-CPST-01-Thread-B-2026-12-14.md)。

## 服务恢复

one-shot 测试结束后执行 `docker compose up -d odoo`。`docker compose ps --all` 显示 `odoo` Up；Docker 容器内部 HTTP 探测 `127.0.0.1:8069/web/login` 返回 200。沙箱内宿主对 `127.0.0.1:8070` 的 curl 被本地网络隔离拒绝，不能据此判断用户浏览器不可访问。
