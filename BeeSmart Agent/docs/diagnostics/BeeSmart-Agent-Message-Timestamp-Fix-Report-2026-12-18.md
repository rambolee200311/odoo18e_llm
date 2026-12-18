# BeeSmart Agent Thread、Message、Run 时间戳修复报告

实施日期：2026-12-18（Asia/Shanghai）  
源码版本：`wd_agent 18.0.1.0.51`  
范围：修复 `/wd_agent/send` 与 Thread 顶栏 Create Skill 操作中的消息持久化时机、`accepted` 处理及助手消息记录时间。未修改 Odoo 核心、消息字段、Run 模型或 Runtime 权限实现。

## 修复结果

### 用户消息及附件

Controller 在现有权限、Thread、公司、预算及知识选择前置校验后，创建用户 Message、`ir.attachment` 及关联，再提交事务。只有提交成功才发出 `accepted`，事件包含真实 `message_id` 和服务端 `create_date`。

Runtime 开始后发生 Provider/Runtime 异常、二次预算阻断、超时或 SSE 断开，不会回滚已提交的用户消息及附件。初始权限、Thread 或预算前置校验不通过时，仍在创建消息前返回。Create Skill 原有的用户消息提前提交也保留，并补上时间戳事件值。

### 助手消息及 Create Skill

普通 Send 在 Runtime 的既有完成/异常处理边界先提交或回滚运行事务，然后用新 `Registry` 游标、同一 `uid` 与 context 创建助手 Message 及输出附件，并提交短事务。异常回复也通过新事务创建；二次预算阻断继续回滚当前 Runtime 事务，不创建助手回复。

Create Skill 的用户消息和 `accepted` 也在 Runtime 前提交。Runtime 结束后，成功时在新短事务中将 Private Skill 草稿、版本和助手回复原子创建；失败回复用新的短事务创建。这样保留草稿与成功确认消息的原子性。

Run/Usage Ledger 代码未改动；仍由既有独立游标持久化状态和耗时。没有增加时间字段，所有显示继续使用 Message 的 `create_date`，分钟精度及用户时区格式保持原方式。

### 前端

前端收到 `accepted` 后立即按 Thread 重读持久化记录，因此展示真实 Message ID、服务端时间和已保存附件；读取使用覆盖式重载，SSE 完成后的再次重载不会重复追加消息。Create Skill 操作也在收到 `accepted` 后立即重读 Thread。

Send 遇到网络异常时先重新读取 Thread，再按服务端接受的 ID 或本次发送基线之后的正文与附件文件名核对。找到已保存消息时不恢复草稿。状态仍不确定时显示提示并禁用重发，用户重新核对后再决定是否重试。

## 事务边界

```text
前置授权与预算校验
  ├─ 未通过：不创建 Message，按现有拒绝路径返回
  └─ 通过：事务 T1 创建用户 Message + 附件 + 关联
            └─ COMMIT 后发送 accepted(message_id, create_date)

Runtime 事务 T2
  ├─ 正常完成/不完整/普通异常：按既有结果边界提交运行侧业务变更
  ├─ Runtime 二次预算阻断：回滚 T2；T1 中的用户 Message 保留
  └─ SSE 断开：关闭游标时回滚未提交的 T2；T1 中的用户 Message 保留

助手短事务 T3
  └─ 新游标创建助手 Message 与输出附件后提交
```

Create Skill 成功时，T3 内的 Skill 草稿、版本及助手 Message 共同提交或共同回滚。Run 状态及耗时仍通过既有独立持久化路径写入。

由于助手 Message 现在位于 Runtime/业务事务提交之后，若后续短事务创建助手消息失败，已提交的业务操作可能没有对应助手消息。按本次约束没有增加队列、重试或异常恢复工程；该窄窗口作为当前限制记录。

## 源码变更

- [`controllers/main.py`](../../wd_agent/controllers/main.py)：用户消息提交后再发 accepted；普通助手消息使用独立短事务；Create Skill 成功草稿及回复在新事务内保持原子性。
- [`wd_agent_action.js`](../../wd_agent/static/src/js/wd_agent_action.js)：accepted 即时重读、刷新去重、断网核对及 Create Skill accepted 处理。
- [`wd_agent_action.xml`](../../wd_agent/static/src/xml/wd_agent_action.xml)：未确认发送状态提示及防止意外重复提交。
- [`chat_display_utils.test.js`](../../wd_agent/static/tests/chat_display_utils.test.js)：补足精确 UTC/Asia/Shanghai 时间与分钟显示断言；同时修复原测试使用 Hoot 不支持的 `toBeTruthy()` matcher。
- [`test_security_integration.py`](../../wd_agent/tests/test_security_integration.py)：HTTP 回归覆盖预提交可见性、附件内容、助手新时间、Provider 超时、Runtime 预算阻断、模拟断流及 Create Skill 成功路径。
- [`test_agent_capabilities.py`](../../wd_agent/tests/test_agent_capabilities.py)：新增预提交消息后撤销 `agent.use` 的跨事务回归；复用既有非管理员账户，消息、权限切换、校验和清理均通过 ORM。
- [`__manifest__.py`](../../wd_agent/__manifest__.py)：版本从工作区 `.50` 提升为 `.51`。

没有修改 `agent_runtime.py`、`usage_ledger.py`、Odoo 核心或数据库 schema；没有改写历史消息。

## `.51` 安全回归补充（CC-SEC-01 v0.2 基线）

本次只核查事务调整直接影响的信任边界：用户消息预提交、SSE accepted、Runtime 入口、助手短事务及其附件。没有重开 CC-SEC-01，也没有重跑完整安全矩阵。CC-SEC-01 的关闭报告仍记录 r47 **132 项通过**；Security Test Matrix 仍为 **40 PASS / 22 PARTIAL / 1 NOT TESTED**，本补充不改变这些实测状态。

### 源码边界核查

| 边界 | 核查结果 |
|---|---|
| 身份、公司及 Thread 授权 | `/wd_agent/send` 从认证请求取得 `uid` 和 context；用该 Environment 查询 Thread、执行 `check_access("write")`，并检查 Thread 公司仍属于当前用户公司后才创建用户消息。请求体里的 `uid`、`user_id`、`company_id` 不用于切换执行身份或公司。SSE 中的业务 Context 只经过 `_clean_context` 保存为展示快照。 |
| 独立 Cursor/Environment 与 sudo | 助手短事务及 Create Skill 短事务均以原请求的 `uid`、context 创建普通 `api.Environment`；助手/附件通过该 Environment 的 ORM 创建，两个 helper 没有 `sudo()`。没有为此次时间修复新建授权旁路。Runtime 主流程沿用请求 Environment。 |
| Owner、资源关联及私有附件 | 用户消息写入已授权的 `thread.id`；助手消息也由 Controller 指定同一个 `thread.id`。输出附件指向新助手 Message 的 `res_model/res_id`，并设 `public=False`。Create Skill 草稿沿用当前 Environment 创建，成功草稿与确认消息在同一短事务中提交。 |
| 提前提交与新任务授权 | 用户消息 T1 提交只保证该条输入持久化。`run_turn` 在 Run Ledger `start_run` 之前仍调用 `_check_agent_capability_fresh("agent.use")`；每次 Function Dispatch 仍单独做 fresh capability 检查。Object Access、Business API、原生 ACL/字段权限/Record Rules 的实现未因事务拆分而改变。 |
| SSE 与刷新 | `accepted` 只携带刚创建的 Message ID 和服务端时间（Create Skill 另带固定 operation 名称），不包含正文、附件或其他资源数据。前端按当前 Thread 通过现有认证 ORM 读取记录；读取拒绝仍由 Odoo 权限边界处理。异常事件仅返回通用失败文本/异常类型，不把其他用户记录或附件写入事件。 |
| Function 副作用与事务语义 | 新事务只负责消息/附件，未在 Controller 的预提交阶段调用 Runtime Function 或 Business API。Runtime、Function 分发及其现有提交、回滚与副作用控制代码未改动；本次没有发现因 T1 提交而在授权前执行 Function 的源码路径。 |

### 定向测试及证据复用

| 安全问题 | 证据与结果 |
|---|---|
| `/wd_agent/send` 伪造身份/公司/Context、跨 Owner Thread | `.51` 时间修复验收已运行的 `TestWdAgentActionRpcHttp` 7 项通过，其中包含会话身份、伪造请求字段、自有 Thread 和跨用户 Thread 的 HTTP 用例。现有身份用例确认 Runtime 使用登录用户，并确认伪造身份字段没有进入业务 Context。 |
| 消息预提交、附件 Owner/关联及跨用户泄露 | 同一 `.51` HTTP 定向运行通过：Runtime 开始前可从独立游标读取已提交用户 Message 与附件字节；`test_private_thread_attachment_blocks_cross_user_http_and_rpc` 覆盖跨用户 HTTP/RPC 附件读取拒绝。这些测试在本次安全补充前已随 `.51` 修复验收执行，本轮没有重复运行。 |
| Capability 撤权及 Function Dispatch | 复用 CC-SEC-01 r47 及矩阵 API-01、API-07、PATH-13 的证据：暴露/Dispatch 的有效 Capability 检查、旧 Function 的重新检查、Responses 等待期间撤销 `agent.use` 后拒绝 Function。Runtime/Function Dispatch 未被本次改动。 |
| Object Access、原生 ACL、字段权限、Record Rules | 复用 CC-SEC-01 矩阵 WS-02/03/05/07/13、API-14 等 r47 证据；这些服务端检查路径及模型实现未因本次事务修改而改变。本轮未重跑等价授权出口。 |
| Business API | 复用 CC-SEC-01 矩阵 API-01…18 中的授权组、Schema、Dispatch、普通 Odoo RPC 边界证据。事务改动未调用或修改 Business API。 |
| T1 提交后、Runtime 入口前并发撤权 | `TestWdAgentCapabilities.test_new_cursor_observes_agent_capability_revocation` 已在既有 Odoo runner 中执行通过：独立事务先确认用户消息已提交，再通过 ORM 撤销 `agent.use`；真实 `run_turn` 入口拒绝，Provider 未调用，无 Usage Run 行，已提交消息仍存在；测试通过 ORM 恢复权限并清理 Thread。 |

### 验收状态与执行限制

- 本轮复用了既有 `cc01-l1-l2-run-09` 容器、`odoo18e_llm` 开发测试库、已有 Docker 网络及 Filestore；没有创建容器、数据库、测试环境或直接连接 PostgreSQL。容器挂载当前工作区 `wd_agent` 源码只读，固定命令包含 `-u wd_agent --test-enable` 和明确的 `cc01/wd_agent:...` 选择器。
- 最终执行的测试选择器共启动 **43 项测试**，容器退出码为 `0`，日志没有 Odoo 测试 `FAIL` 或 `ERROR: Test` 汇总。包括上述撤权新路径。启动时出现现有诊断 `Model column.filter.field.info has no table`，Object Access 用例还记录了一次被测试捕获的 `wd_agent_access_model_id_unique` 重复键错误；均未导致测试失败。
- 最终日志：`/private/tmp/bsa_sec51_existing_docker_20261218/cc01-l1-l2-run-09-final.log`。`cc01-one-shot` 固定参数 `/wd_agent:cc01` 实际解析成类选择器而没有启动测试，因此不计入通过证据。
- 测试过程按授权停止 `bee-smart-ipcc03-l2-odoo-1`，每次均使用退出陷阱重启。最后一次测试结束后容器为 `Up`，`http://127.0.0.1:8070/web/login` 返回 **HTTP 200**。开发服务已恢复。
- 本轮没有调用 `psql`、`dropdb` 或其他独立数据库客户端；运行使用 Odoo 原生 `-u wd_agent` 测试命令及 ORM 测试夹具。**测试代码中的既有夹具例外：**本次所复用的 `TestWdAgentSecurityIntegration.setUpClass` 仍含有 `env.cr.execute` 的兼容性查询和事务内 `ALTER TABLE ... SET DEFAULT`；这段测试源码不是本次新增，随既有选择器执行。它与“测试数据及临时权限通过 ORM、禁止直接 SQL”的要求不完全一致，应后续单独修整该旧夹具；本轮没有运行独立 SQL 命令或自行编写 SQL。
- 保留早期尝试记录：初次 runner 因 `base.user_public` 外部 ID 不存在而在夹具加载时失败；改为复用已有非管理员账户后，第二次暴露了测试把 abstract `wd.agent.usage.ledger` 当作记录模型查询的问题。现改为查询实际记录模型 `wd.agent.usage.run`，最终 43 项通过。最早本地 Python 环境缺少 `pyjwt` 的尝试记录及之前临时 PostgreSQL 违规操作的更正记录也保留如下文。
- **操作更正记录**：此前我未经授权在本机临时 PostgreSQL 上运行过一次只读 catalog `SELECT` 确认临时库名，并用 `dropdb` 删除我创建的临时库；这违反了项目约束。该实例没有连接 Odoo 业务库，未查询或改变 Odoo 业务数据。主机临时实例及临时库已停止并清理。
- 后续曾按先前环境准备授权临时启动 Docker PostgreSQL，但收到“复用现有环境、不要新建”的指示后，未运行 Odoo，也未创建 Odoo 测试库。该临时 PostgreSQL 容器、卷、网络和拉取的镜像现已删除。
- 对非本次变更触及的 Capability、Object Access、Business API、原生 ACL/Record Rules、Dataset 和历史附件路径继续复用 CC-SEC-01 r47 与已有矩阵证据；本轮没有重跑完整矩阵。
- 测试环境及数据库操作边界已修正并记录在 [项目 AGENTS.md](../AGENTS.md)：复用项目 Docker Odoo 和指定开发测试库；通过 ORM 和原生测试机制准备、检查及清理数据；不得连接生产或擅自直连数据库。
- 当前可确认的安全结论是：源码未新增不同身份 Environment、未新增 helper 内 `sudo`、Runtime 入口仍有新鲜 Capability 检查；本轮新增的跨事务撤权测试已实测拒绝未授权 Runtime 操作，同时保留已提交的用户消息。其余授权边界由本轮 43 项定向测试及 CC-SEC-01 已有矩阵证据共同覆盖。

## 验收证据

| 场景 | 验证 | 结果 |
|---|---|---|
| HTTP 事务与权限回归 | `TestWdAgentActionRpcHttp`，7 项 | PASS，Odoo 命令退出码 0。包含跨用户 Thread 拒绝、附件私有访问、正常 Send/附件、超时、Runtime 预算阻断、`GeneratorExit` 断流及 Create Skill 成功路径。 |
| `.51` 定向安全回归 | 既有 `cc01-l1-l2-run-09` runner，43 项选择测试 | PASS，容器退出码 0。包含 Capability、Object Access、Business/原生安全路径、Dataset/Owner 路径及新增撤权回归；未重跑全量矩阵。 |
| 预提交后并发撤权 | `TestWdAgentCapabilities.test_new_cursor_observes_agent_capability_revocation` | PASS。用户消息已提交后，独立事务撤销 Capability；Runtime 入口拒绝，Mock Provider 未调用，无 Usage Run 记录，用户消息保留，权限和测试 Thread 由 ORM 恢复/清理。 |
| 用户消息和附件先提交 | Mock Runtime 开始前用独立 Registry 游标重读用户消息、附件名及附件字节 | PASS；附件内容为测试载荷 `persist before runtime`，Runtime 启动时已可读取。 |
| 助手记录时间 | HTTP 测试比较用户与助手 `create_date`；延迟 Mock Provider 浏览器请求也验证前后顺序 | PASS；助手记录时间晚于用户消息。 |
| Run 独立持久化 | `TestWdAgentUsageLedger`，11 项 | PASS，退出码 0；Run 状态、响应统计、回滚后独立保留及耗时测试通过。 |
| 时区及分钟精度 | Hoot `@wd_agent/chat_display_utils`，5 项 | PASS；`2026-12-16 07:02:06 UTC` 在 `Asia/Shanghai` 显示为 `2026-12-16 15:02`，秒被隐藏。 |
| 延迟执行中的真实 UI | 当前 `.51` 源码，临时 Odoo 测试库 + 本机固定回复 Mock Provider（12 秒延迟） | PASS；页面显示 `Working…` 时用户消息及时间已出现；Mock 回复结束后助手消息出现。 |
| 刷新与重复消息 | 页面刷新后检查 DOM 消息数量 | PASS；用户消息 1 条、助手消息 1 条。 |
| UTC/用户时区交叉核对 | 临时 UI 测试库实际 Thread 所有者时区 `Asia/Shanghai`；数据库 UTC 与页面分钟时间对照 | PASS；例如用户 Message 为 `03:26:48 UTC`，页面显示 `11:26`；助手 Message 为 `03:27:01 UTC`，页面显示 `11:27`。 |
| Run 实际耗时样本 | 同一临时 UI Run 记录 | 状态 `completed`，开始 `03:26:48 UTC`，结束 `03:27:01 UTC`，`elapsed_ms=12669`。 |
| 生产/真实 LLM | 未访问生产环境；仅调用本机 Mock Provider | 符合约束，真实 LLM Token 消耗为 0。 |
| 测试后服务恢复 | 既有 `bee-smart-ipcc03-l2-odoo-1`，`127.0.0.1:8070/web/login` | PASS；测试结束后容器 `Up`，HTTP 200。 |

前端测试最初遇到原用例 `toBeTruthy is not a function`；将该断言改为受支持的 Hoot matcher 后，最终同一 suite 为 **5/5 PASS**。Run Ledger 在另一个全新临时库初次执行时缺少既有 Runtime 测试所需的 `model_id`，补齐临时 `mock-model` 参数后最终 **11/11 PASS**。上述是测试夹具/断言设置问题，不是业务代码失败。模拟断流用例通过 `GeneratorExit` 触发 HTTP 流关闭，Odoo 输出预期的断流线程异常日志；测试进程退出码为 0，独立查询确认用户消息存在。

## 任务关闭与后续事项

用户已批准关闭 `.51` 消息时间戳修复。以下窄异常恢复窗口转入后续 **CC-PERF-01**：Runtime/业务事务已提交后，若助手 Message 的独立短事务创建失败，已完成的业务操作可能没有对应回复。届时结合实际故障率和性能证据评估可观测性及最小恢复手段；本次不加队列、重试或通用恢复框架，也不扩大 CC-SEC-01。

## 环境及清理

本报告包含两组环境，现分开记录：

- `.51` 时间戳功能及 UI、Run、HTTP 事务测试使用临时数据库 `bsa_msg_timestamp_fix_20261218` 和独立临时 Filestore；该临时数据库、Filestore、UI 容器和本机 Mock Provider 已按当时验收记录清理。这组测试没有操作共享开发数据库。
- 后续 `.51` 定向安全回归获准复用既有 Docker Odoo、测试容器 `cc01-l1-l2-run-09`、`odoo18e_llm` 开发测试库和其 Filestore。既有 runner 执行 `-u wd_agent`，因此开发库中的模块已升级到当前 `.51` 源码。43 项选择测试退出码为 0；新增消息、Thread 和临时权限由测试通过 ORM 清理/恢复。测试结束后原 Odoo 服务恢复，8070 `/web/login` 返回 HTTP 200。此处不能再表述为共享开发库“未修改”。
- 本轮安全回归没有新建容器、数据库或测试环境，没有访问生产环境，也没有调用真实 LLM。没有使用 `psql`、`dropdb` 或独立 PostgreSQL 客户端。
- 复用 runner 选择的 `TestWdAgentSecurityIntegration.setUpClass` 仍含有既有 `env.cr.execute` 兼容性查询及事务内 `ALTER TABLE ... SET DEFAULT`。这些测试源码不是本次新增，但随 Odoo 原生测试执行；与全程 ORM 的约束不一致，已记录为测试资产的遗留项。没有通过直接 SQL 独立核查该 DDL 是否留下 schema 默认值。
- 更早的本地临时 PostgreSQL 和临时 Docker PostgreSQL 尝试及其清理继续作为历史失败证据保留；曾运行本机 catalog 查询及 `dropdb` 的违规更正记录不删除。它们没有连接或变更生产业务库。

本次 `.51` 修复验收本身没有发布或部署生产环境。离线正式包、Ubuntu 升级验收和 GitHub 交付记录见本目录对应 `.51` 发布验收报告。
