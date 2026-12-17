# BeeSmart Agent SRS Addendum — CC-02 v0.2

状态：实现映射增补，更新于 2026-12-17。上游基线为冻结的 CC-02 v0.2；本文不修改 SRS 主文档，也不改变 CC-01 权限决策。

## 用户可见需求与当前实现

| 需求 | 实现映射 | 验收状态 |
|---|---|---|
| 用户请求 Agent 为自定义查询生成 List View 时，完整查询结果先写入 Local Data Workspace Dataset。 | `search_records(result_mode="local", columns=...)` 稳定分页并物化；Sample 不提供交付用 `result_ref`。 | L1/L2 PASS；TV01 首轮及用户请求重跑均部分交付；TV02 首轮部分交付、重跑因 Responses 传输中断未生成 Dataset；TV03 Worker 环境失败；详见 HVR。 |
| Agent 只用 Dataset 引用生成结果 List View，不可将查询结果动态视图附着到业务模型。 | Function 暴露唯一 `create_dataset_view`；旧 Function 在 Dispatcher 无副作用拒绝；结果模型固定为 `wd.agent.result.row`。 | L1/L2 PASS。 |
| 查询投影、受控计算可生成 Dataset，并可由 Agent List View 只读查看。 | 复用现有 Many2one 投影、Dataset 转换、Local Python Worker 和 Dataset owner 校验。 | L1/L2 PASS；真实业务结果待用户判断。 |
| Dataset 视图不可通过 UI/RPC 修改结果或源业务记录。 | 只读 Dataset Action/View、ORM ACL、owner 检查及无可写源业务关系入口。 | 组件 UI/RPC 测试 PASS；B 用户打开只读 Dataset 列表，A 用户跨 owner 无数据；A 的拒绝提示为空白页。 |
| 历史 Agent 直接业务模型 Action 不得回退到源模型默认列表。 | 精确登记的 13 个 Action 保留作失效定位记录、原关联 View 停用；入口先经 Agent 资源 Action 安全检查。 | 本地迁移与 L1/L2 PASS。 |
| Agent Dataset View 不干扰普通 Odoo 原生业务菜单。 | Agent View 显式绑定 Action，并在 Odoo 默认视图选择中隔离。 | 组件测试 PASS；普通用户 A 的原生菜单仍显示标准业务列表，Agent Dataset Action 不呈现给 A。 |

TV01 出库单列表和 TV02 Sunrise 关联投影各有一次首轮执行及一次由用户明确要求的独立重跑；两个 Thread/Run 的结果均保留，未覆盖首轮证据。TV03 Sunrise Dataset 汇总首轮执行，随后用户修订筛选范围并另行完成分类筛选任务。真实结果及限制见 HVR 与各独立执行报告。TV04 为非强制探索项，未执行。
