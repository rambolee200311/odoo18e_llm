# BeeSmart Agent 权限与动态视图 SRS/TDD 修订方案

## 1. 文档属性

| 属性 | 内容 |
|---|---|
| 状态 | Draft v0.1，供 CC-01/CC-02 评审 |
| 关联 | Implementation Plan、CC-01、CC-02 |
| 本轮 | 提出修订条款与追溯关系；不覆盖现行冻结 SRS/TDD，不修改四份核心架构治理文件 |

## 2. 修订原则

1. 保留当前 SRS/TDD 和架构治理文件作为历史基线；批准后以新版本/增补方式变更，不覆盖原文件。
2. CC-01 与 CC-02 的要求明确标记实现状态；未经实施与验收不得描述为已实现。
3. 不改 Security Policy 中 Agent Object 全局 grant 与 Business API 独立授权决策。
4. 不将 Odoo 原生 ACL/Record Rules 复制到 Agent 自建授权算法。
5. 对原 SRS/TDD 中允许业务模型动态 List View 的条款作明确替代，而非静默删改。

## 3. SRS 修订草案

### SRS-SEC-NEW：用户有效 Agent 功能权限

> Agent 功能使用资格由当前用户所属的全部有效 Odoo 组决定，包含 Odoo 通过隐含组关系赋予的有效组。代码中为该功能声明的任一有效组授权即允许该功能；没有匹配授权时拒绝。系统必须在服务端功能边界统一检查，不能只依赖界面隐藏、Thread Prompt 或模型选择。
>
> 该功能权限只决定用户能否使用 Agent 功能，不授予任何业务数据访问。业务模型读取仍要求模型级 Agent Object grant，并由 Odoo 当前用户 ORM 执行 ACL、Record Rules、字段和公司范围。
>
> Agent Object grant 仍为每模型唯一的全局授权配置；该 grant 不按 Odoo 用户组、个人或管理员身份累加。Business API 继续使用独立的注册/Enabled/API 自身授权路径。

### SRS-SEC-OWNER：生成资源所有权

> Agent Dataset、生成 Action/View 的所有权由服务端 Result Header owner、关联 Run、有效期和 Header 登记的精确资源引用确定。Odoo groups_id 仅用于界面级可见性限制，不定义资源 owner。改变组成员不得改变 Header owner，也不得授予读取其他用户 Dataset 的权利。
>
> 非 owner 对 Action/结果资源的后端请求必须被拒绝；Result Row 继续遵守 owner Record Rules。资源清理不得删除普通用户、移除组成员或删除被其他资源引用的组。

### SRS-DATA-VIEW：查询结果 List View

> BeeSmart Agent 为用户查询或计算产生的所有自定义 List View，必须以 Local Data Workspace Dataset 为数据源，并在 Agent 临时结果模型上展示。该要求适用于简单单模型查询和复杂多模型、投影、转换查询。
>
> Agent 不得针对查询结果在源业务模型上创建动态 View/Action。模型提示不是执行约束；服务端工具定义与 Dispatcher 必须拒绝该路径。
>
> 用户要求打开已有 Odoo 业务界面时，系统复用可信的既有 Action，不创建或修改业务 View、Action 和菜单。模型不得提交任意 Action ID 或执行任意 Action。
>
> 结果 Action 必须绑定自己的 List/Search View ID；业务菜单的默认视图解析不得选中 Agent 生成的 View。

### SRS-ERR：权限错误与运行诊断

> 功能权限拒绝、Agent Object grant 拒绝、Odoo 原生权限拒绝、Business API 自身拒绝、Dataset owner/TTL 拒绝、无效结果来源与程序异常分别分类。不得将确定的权限拒绝伪装为通用结果丢失。服务端日志记录安全、可核实的判定层和理由，并对凭据与业务数据脱敏。

### 当前 SRS 条款的明确处理

当前 BeeSmart Agent SRS BR-07、FR-DATA-04 等允许简单查询直接生成业务模型 View。获批后应修订为：

- 直接业务模型查询仍可作为源数据访问路径，但结果列表必须物化为 Dataset。
- create_model_view 与 create_recordset_view 不再作为 Agent 自定义查询结果 View Function。
- create_dataset_view 是唯一结果 List View Function。
- 已有业务 Action/菜单完全独立，不纳入 Agent 查询结果视图路由。

对应冲突在 SRS Gap/Revision History 中列明，并保留原要求历史版本。

## 4. TDD 修订草案

### TDD-AUTH-FEATURE：统一功能权限解析

在现有 wd_agent 安全代码中实现一个无数据库授权状态、无跨请求缓存的功能检查入口。维护有限 capability code 到现有 Odoo group XML ID 映射；通过当前用户 Odoo 原生 has_group 解析直接/隐含组；任一组授权即放行，未知 capability 与失效引用失败关闭。

所有当前 Agent 专属功能判断在 Controller、Runtime、Knowledge、Analytics、Pricing 等可信服务边界调用该入口。迁移前先列出当前每处 group gate 和其现有语义，迁移后逐项对照，不能有权限扩张或漏检。

实际模型访问使用现有 wd.agent.access._check_model_operation：
- 唯一 Agent 模型 grant 检查；
- Odoo 当前用户 access check；
- 实际搜索/读取在当前 env 完成。
禁止对 ir.model.access 做手工 union；不改变 Odoo Record Rules。

### TDD-AUTH-RESOURCE：所有权和 Action/View 可见性

- owner 是 Header.owner_id；必须匹配当前用户、有效 Run/TTL 与精确 resource_refs_json 登记。
- groups_id 仅作粗粒度 UI visibility，不作为 owner 证据。
- Owner group 成员变化不失败、不增权。任何非 owner 的 Action 读取或 Dataset Row 读取在服务端拒绝。
- cleanup 通过 Header resource refs 和跨记录引用判断；不得删除组成员、普通用户或非 Agent 资源。
- Business API 的注册/Enabled/业务 scope 不经过该功能解析器的 Object grant union，不改变其独立路径。

### TDD-DATASET-VIEW：Runtime 视图接口

#### 查询材料化

需要交付 List View 时，Runtime 用当前用户 ORM 查询并投影到现有 Local Data Workspace typed-row 数据集。单模型显示列也转换为 dataset columns。完整业务结果不发给 LLM。

#### Tool definitions

- 自定义结果工具只公开 create_dataset_view(result_ref, fields?, order_by?)。
- 该 Function 不接受 model、source domain、record IDs、Action/View ID、任意 context。
- create_model_view/create_recordset_view 从模型工具定义中去除。
- Dispatch 对 legacy 名称明确拒绝，不能进入源业务 view generator 分支。
- _INSTRUCTIONS 说明只有 Dataset 结果可以创建自定义 List View；无结果引用则不能创建查询结果 View。

#### View/action 构建

View Generator 从已验证 Dataset Header/schema 取得列定义和 row scope。固定 res_model 为 wd.agent.result.row；Action domain/context 由服务端生成并绑定 Header；显式设置 view_id/search_view_id。每个 Resource 创建后登记在 Header。Odoo 原生 default view 对 Agent View 做排除并维持高 priority。

#### 既有业务 Action

现有可信 action reference 来自服务端页面上下文或已有固定业务入口。禁止把 LLM 参数直接用于 ir.actions.act_window 搜索/调用。若没有可信 action context，不创建新 view/action，返回使用原生菜单导航的操作建议。

### TDD-MIGRATION：历史资源

- 按 Result Header.resource_refs_json 精确识别 Agent 资源，名称前缀仅作辅助确认。
- 对 source-model Agent primary views 导出数据库升级前可恢复快照；停用并排除 default selection。
- 仅中和唯一对应且可证明属于 Agent 的 Action；保留业务 View/Action/菜单和其权限配置不变。
- 无法确认来源、与普通 Action 共用或不能安全恢复的资源保持原状并报告。
- 用户组及成员不迁移、不删除。保留 owner-specific groups 作为可选 coarse UI filter，取消唯一成员断言。
- Migration 必须幂等；本地隔离库验证重复执行和数据库备份恢复路径。

## 5. 组件责任追溯

| 需求 | 主要技术组件 | CC | 验收证据 |
|---|---|---|---|
| SRS-SEC-NEW 功能权限并集 | 现有 Agent Access 接口；调用点 inventory；Odoo has_group | CC-01 | 直接组/隐含组/多组 L1 与 L2 |
| Object/Odoo 权限分离 | agent_access.py + 当前 env ORM | CC-01 | Object grant × native ACL/Record Rules 矩阵 |
| SRS-SEC-OWNER 结果 owner | result_set.py、view_generator.py、现有 row Record Rules | CC-01 | owner/non-owner/组成员变更集成测试 |
| SRS-DATA-VIEW Dataset only | agent_runtime.py、Workspace materializer | CC-02 | Function schema/dispatcher 无副作用拒绝 |
| Action/View 隔离 | view_generator.py、ir_ui_view.py、Odoo action view_id | CC-02 | 菜单原视图、Agent Action 显式绑定 UI/L2 |
| 旧资源迁移 | module migration、Header.resource_refs、升级备份 | CC-02 | 精确清单、幂等和恢复测试 |
| SRS-ERR 错误诊断 | Runtime error map、ERROR logger | CC-01 + CC-02 | 结构化错误与脱敏日志 |

## 6. 追溯与版本控制要求

批准后版本化更新：
- BeeSmart Agent SRS 的 Security Management、Data Access、错误语义和验收标准。
- BeeSmart Agent TDD 的权限入口、授权责任边界、Runtime Tool Contract、Workspace 结果 View 与迁移细节。
- 对 SRS BR-07/FR-DATA-04 的变更注明“以新决策取代旧直接业务模型 View 允许项”。
- 每个新条款关联 CC-01/CC-02 验收项和源码组件。历史验收证据保持原样；旧版本不覆盖。

## 7. 评审决策清单

- 批准功能 capability 授权并集仅作用于 Agent 功能门禁，不作用于 Agent Object grants。
- 批准保留 owner-specific group 作为 UI 粗粒度过滤，但 owner 由 Header/资源登记验证。
- 批准所有 Agent 自定义查询 List View 强制 Dataset。
- 批准移除两个直接源模型视图 Function，并由服务端拒绝 legacy 调用。
- 批准 CC-01 先做 L1/L2，CC-02 后做真实 Agent 与浏览器 UI 验收。
- 批准历史 Agent 业务 View/Action 精确、可恢复迁移；来源不明资源保持原状并报告。

本文件仅是 SRS/TDD 修订提案，批准后再更新冻结文档。
