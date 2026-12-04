# RCA-001 — Agent 工具识别与调用

**关联缺陷：** DEF-M4-002  
**状态：** 部分确认；历史 Provider 原始请求未留存  
**基线：** `8f7ebd259cda414baae46fa91b1d55948ba481a0`；Odoo 18 / `odoo18e_llm`

## 用户预期与实际行为

失败报告把多组“未调用工具”概括成 Retriever / Office 已配置后 Agent 仍拒绝使用。只读 ORM 核查发现，这个概括不适用于所有 Thread：

| Thread 样本 | 当前持久化工具与调用 | 调查判断 |
|---|---|---|
| 795、799–800、802–809、812–823 中列入 TV 重复项的 Thread | `tool_ids` 为空，且没有工具调用记录 | 这些运行不能证明 Agent 在工具可用时拒绝调用。Provider 当时实际收到的原始请求未留存，不能把推断写成线路级证据。 |
| 797（TV-02） | 已绑定 `odoo_record_retriever`、`office`，产生 7 次 Retriever 调用，没有 Office 调用 | TV 执行报告“无工具调用”的描述与 Thread 记录不符；实际失败发生在查询规划 / Office 路由阶段。 |
| 794（TV-13） | 两种工具可用；两次 Retriever `discover`、随后一次 Office `create` | 工具调用功能可用，但模型发现失败后选择了错误 Office action。 |
| 826（本轮诊断复现） | 发送前在 UI 选择 GPT-5.6 Luna、`odoo_record_retriever`、`office`；实际产生 5 次 Retriever 调用、无 Office 调用 | 正确选择工具后 Provider 能执行 Retriever；失败在模型发现及查询规划，不是浏览器或工具接管故障。 |

## 代码证据

- M2 的 Office 工具绑定 / 过滤逻辑位于 `office_engine/office_engine_m2/models/llm_thread.py:155-169, 326-335`；Provider 请求中的 Office 工具集合取自 Thread 已绑定工具。
- M3 只在 `_office_is_active()` 且同时存在 Office 与 Retriever 时注入 Registry Discovery / 导出指引：`office_engine/office_engine_m3/models/llm_thread.py:172-214`。
- TV-02 Thread 797 的当前 owner-context 检查显示 `_office_is_active()` 为 False。该请求没有明确 Excel / 文件格式词，M2 对无附件文件任务的路由识别要求同时命中文件格式和动作：`office_engine/office_engine_m2/models/llm_thread.py:116-137,171-182`。因此没有注入 M3 专用发现和导出指引；但 Retriever 本身仍被调用。

## 根因结论

存在两种不同情况，不能合并成“Agent 不会调用工具”：

1. 多个失败 Thread 当前没有绑定工具，也没有调用记录；这些样本的工具可用性前提不成立。由于历史 Provider payload / UI 预选审计没有保存，只能确认 Thread 状态和调用记录，不能证明每一次具体 HTTP 请求的工具字段。
2. 已绑定工具的样本确实调用了 Retriever；但 Thread 797 未进入 M3 Office 路由，Thread 794 和 826 则在发现模型后没有继续使用正确的导出 action。

**范围化结论：** DEF-M4-002 的“无工具失败”有一部分由执行配置缺失造成；在工具已绑定的样本中，实际缺陷是路由 / 计划没有走到 Office 导出。当前没有证据证明真实 Provider 对已暴露工具普遍拒绝调用。

## 待验证 / 后续

- 后续 TV 应把“Thread 发送前工具选择”和“Provider payload 的工具定义”作为可审计前置证据；当前原始 TV 仍保持 FAIL，不改写标准。
- 独立验证无文件格式词的自然语言导出请求是否应该激活 M3 Office 路由。
- Provider 原始请求不存在于当前 Thread 持久化记录中，无法追溯历史请求的确切 schema。
