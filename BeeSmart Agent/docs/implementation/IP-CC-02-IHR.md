# IP-CC-02 — Implementation History Record

| 属性 | 内容 |
|---|---|
| 基线 | IP-CC-02 v1.0 |
| 模块 | `wd_agent` |
| 实施版本 | `18.0.1.0.13` |
| 数据库 | `odoo18e_llm`（复用现有数据库） |
| 日期 | 2026-12-08 |
| 状态 | 验收通过，正式关闭 |

## 目标

将 Runtime 知识输入切换到 Knowledge Catalog 当前已发布版本；在现有 Composer、Message、Controller、Runtime 和事务外诊断日志上实现 Auto、Manual、Auto + Manual、All，并记录每个 Run 实际注入的知识及 Manifest 哈希。

## 实施内容

1. 在 `wd.agent.message` 增加 `knowledge_mode`、`knowledge_selection_ids`、`knowledge_manifest_json`。每次消息独立保存选择，未创建 Thread 级或 Run 管理模型。
2. Composer 加入四种模式选择。Manual 和 Auto + Manual 显示当前用户可读、active 且有已发布版本的 Mapping/Skill 多选项；切换 Thread 时恢复最近一条用户消息的模式和选择。
3. `/wd_agent/send` 校验模式与 ID 格式，使用当前用户 ORM 检查选择项；诊断不存在、不可读/停用和无当前发布版本的选择。无效项不注入，也不提升权限。
4. Runtime 改为按当前用户权限从 Catalog 读取当前发布版本，不再从静态 Markdown 文件加载运行时正文。实现四种模式、别名/模型提示匹配、Skill→Mapping 单向关联、去重与稳定排序。
5. 保留既有泛订单及复合出入库的窄兼容分支；该分支只加载已知 Inbound/Outbound 文档对，不反向展开普通 Mapping 的关联 Skill。
6. `knowledge_manifest_json` 在默认 flush 的 Odoo Savepoint 中写入；Savepoint 外捕获诊断写入失败。随后调用现有事务外 logger。两种诊断写入均不作为阻断模型请求的条件。
7. Manifest 记录 Run、Thread、Message、模式、实际注入版本、来源/理由、警告及三个不同用途的 SHA-256。响应请求和 Function Calling 事件携带相同 `run_id` 与 `manifest_sha256`；Manifest 和知识正文不重复写入诊断事件。
8. 增加 18.0.1.0.13 post-migration：将四个旧自动加载 Skill 对应 Mapping 的 aliases/model_hints 按稳定去重并集回填到 Skill。保留管理员已有顺序和值；不改正文、哈希、Mapping、关系或 Package Skill 元数据。

## 交付文件

- `wd_agent/models/agent_message.py`
- `wd_agent/controllers/main.py`
- `wd_agent/models/agent_runtime.py`
- `wd_agent/models/knowledge_catalog.py`
- `wd_agent/static/src/js/wd_agent_action.js`
- `wd_agent/static/src/xml/wd_agent_action.xml`
- `wd_agent/static/src/scss/wd_agent_action.scss`
- `wd_agent/migrations/18.0.1.0.13/post-migrate.py`
- `wd_agent/tests/test_runtime_knowledge.py`
- 更新的 `wd_agent/tests/test_knowledge_catalog.py` 与 `tests/__init__.py`
- `wd_agent/__manifest__.py` 版本提升至 `18.0.1.0.13`

## 未纳入

未改 Mapping/Skill Markdown 正文、Provider Conversation 语义、Tool Schema、ORM/Workspace/Worker/View、Prompt、数据权限、业务模型或 PVT。未调用真实 LLM，未执行产品业务任务。
