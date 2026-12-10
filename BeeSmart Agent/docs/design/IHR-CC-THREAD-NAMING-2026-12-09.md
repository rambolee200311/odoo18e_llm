# IHR — CC-THREAD-NAMING 实施报告

| 项目 | 记录 |
|---|---|
| CC | CC-THREAD-NAMING v0.1 |
| 日期 | 2026-12-09 |
| 模块版本 | `wd_agent` 18.0.1.0.18 |
| 数据库 / 环境 | 本地 Docker Odoo 18 CE；`odoo18e_llm`；浏览器地址 `http://127.0.0.1:8070` |
| 结果 | L1/L2/L3 技术验收 PASS；原 Run 02 的 INCOMPLETE 保留为历史证据，业务数据正确性未核对 |

## 实施内容

1. 在现有 `wd.agent.thread` 增加 `title_state` 四态：`pending`、`attempted`、`auto`、`manual`。新建默认名称为 `New Agent Thread` 的 Thread 初始为 `pending`；已有名称或用户写入名称锁定为 `manual`。客户端不能直接写 `title_state`。
2. 首轮且仍为默认名称的 Run，在正常 Responses Instructions 中附加简短标题格式要求。模型在同一 Responses 文本输出开头返回内部标记 `[[WD_AGENT_THREAD_TITLE:...]]`；流式过滤器在保存和展示前移除标记。相同 Instructions 用于该 Run 的工具续调。没有标题专用 Responses 请求、Function 或工具 Schema。
3. Run 结束时复用当前 ORM 事务及一个短 Savepoint/Thread 行锁，重新读取名称和状态后才写入自动标题。模型网络调用期间不持锁；已提交的手工改名优先。标题生成或写入失败不阻断原任务。
4. 删除 Controller 以首条消息截取 96 个字符作为名称的逻辑。
5. 在现有 OWL Thread 标题区域增加重命名、保存和取消入口。保存后更新当前标题和侧栏记录；不使用 `sudo()` 绕过现有 Thread 权限。
6. 在正式 SRS v1.0 增补 FR-AG-07，并将实施及验收状态关联到本报告、ATR 和 L3 报告。

## 涉及文件

- `wd_agent/models/agent_thread.py`：默认标题、四态、手工锁定和自动标题事务。
- `wd_agent/models/agent_runtime.py`：首轮标题约定、内部标记解析、流式剥离及运行诊断。
- `wd_agent/controllers/main.py`：移除固定截断命名。
- `wd_agent/static/src/js/wd_agent_action.js`、`wd_agent/static/src/xml/wd_agent_action.xml`、`wd_agent/static/src/scss/wd_agent_action.scss`：OWL 用户改名交互。
- `wd_agent/tests/test_thread_naming.py`、`wd_agent/tests/__init__.py`：L1/L2 定向测试。
- `wd_agent/__manifest__.py`：版本升至 18.0.1.0.18。
- `docs/SRS-BeeSmart-Agent-v1.0.md`：FR-AG-07 及验收状态。

## 验收结果

- L1：10 个 `TestWdAgentThreadNaming` 用例启动；最终定向 Odoo 命令退出码为 0，未发现该测试类的失败或异常。测试覆盖四态、后续不覆盖、用户名称优先、标记跨流块解析与用户文本清洁、同一 Responses/Function Calling 链路、标题写入异常不阻断任务及现有用户访问边界。具体记录见 [ATR](ATR-CC-THREAD-NAMING-2026-12-09.md)。
- L2：Runtime/Controller 集成夹具确认标题随普通 Responses 输出获取；测试中的正常链路为 2 次 Responses（包含 1 次 Function Calling），标题没有额外请求或 Function；Instructions 在续调时一致，最终用户文本不含内部标记。
- 浏览器集成：首次 L3 Run 证明自动命名、手工改名、后续不覆盖及刷新/重新打开持久化；其第二次后续 Run 以 `GeneratorExit` 中断，历史状态保持 `INCOMPLETE`。之后按用户授权执行的补充 L3 验证证明自动标题在后续成功交付后保持不变，且返回的 List View 可打开。结合已有证据，L3 技术验收 PASS。详见[原始 L3 报告](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/L3-Execution-Report-2026-12-09.md)及[补充 L3 报告](../../prototype/evidence/PVT_20261209/CC-THREAD-NAMING/Supplemental-L3-Execution-Report-2026-12-09.md)。

## 工程记录与限制

- 两次早期测试启动失败属于测试夹具对共享数据库的假设错误：数据库无 `base.user_demo`，且自定义 Partner 有额外必填字段。夹具已改为复用现有内部非管理员账号（若无此类账号则跳过 ACL 用例），不创建业务用户数据。
- 最终 Odoo 测试日志仍出现已有的 `Model column.filter.field.info has no table` Registry 错误日志及 worlddepot deprecation warnings；定向测试继续执行并以退出码 0 结束。这些问题不由本 CC 修改。
- 未改动 Mapping、Skill、业务数据、工具 Schema 或 Runtime 任务执行路径；未核对库存业务结果。
- 原始 Run 02 在视图工具成功后，末次 Responses 请求因 `GeneratorExit` 中止；该记录没有重试或覆盖。补充 L3 验证按原授权完成后续成功交付的证据；期间没有修改产品代码、Prompt、Mapping 或 Skill。

## 架构方法论对照

按项目 `AGENTS.md` 对照归档的最新《ERP Agent 架构设计思想 V1.2》《ERP Agent 建设与验证指南 V1.1》《ERP Agent 负向架构设计原则 V1.3》。本改动只响应已批准的 FR-AG-07，复用 Responses、Thread、ORM、事务和 OWL；没有标题服务、任务规划器、上下文引擎、业务验证器、额外门禁或新增模型请求。标题语义由 LLM 提供，确定性标题状态、权限与持久化由 Odoo 管理。诊断日志或标题处理失败不阻断用户任务。
