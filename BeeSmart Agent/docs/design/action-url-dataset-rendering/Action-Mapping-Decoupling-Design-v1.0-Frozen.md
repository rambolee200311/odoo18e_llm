# 独立公共 Action Mapping — 最小改造方案 v0.1

状态：**v1.0 Frozen，已批准实施**  
日期：2026-12-21  
范围：将模型导航 Action 元数据集中到一个独立的公共 Business Mapping；保留现有 `describe_model` 解析与安全校验，不改生产数据。

## 1. 结论

现有源码中的 Action 探查已经不依赖当前 Run 的 Skill Selection 或 Knowledge Manifest。`describe_model()` 直接调用 `_mapping_navigation_actions(model_name)`；后者从当前有效、已发布的公共 Mapping 中读取 `wd_agent_actions`。因此 Auto、Manual、All 或未选择 Skill，不应改变该解析器的结果。

当前配置仍分散在 `mapping.inbound_order`、`mapping.outbound_order` 和 `mapping.stock` 的 Markdown 正文中。生产 Knowledge Catalog 当前显示的 `mapping.outbound_order` v1 与 `mapping.stock` v1 均没有 `wd_agent_actions` 块。用户提供的生产 Run 回答也报告了 228 行 List View 已创建，但没有返回逐条 Action 链接。现有数据配置与此现象一致；尚未取得该生产 Run 的 `describe_model` 原始 Function 返回，因此运行时缺失值尚无直接 JSON 证据。

最小改造是增加单独的公共 Mapping `mapping.navigation_actions`，把现有 Action 配置集中到其已发布正文；从三个业务 Mapping 移除重复 Action 块。`describe_model` 只从该指定 Mapping 读取 Action 元数据，继续使用现有解析和权限校验，不读取 Skill 或 Manifest，不新增模型、Function 或权限。

## 2. 实际证据与源码现状

### 2.1 生产现象

- Administrator 提供的生产对话记录：Manual 模式下查询结果 List View 创建成功，共 228 条；助手称模型元数据未返回可用订单/出库单导航 Action，因此未生成逐条链接。
- 生产 Knowledge Catalog 页面显示 `mapping.outbound_order` 为 Published v1、`mapping.stock` 为 Published v1。已查看的两个版本正文均无 `wd_agent_actions` 代码块。
- 该对话选择了 `Outbound Order Skill`。这说明 Skill 已参与该次 Manual Run，但不足以证明 Skill 会控制 Action 探查；对应 `describe_model` 原始 Function 结果及 Provider 工具轨迹未取得。
- 生产模块版本和 Runtime 源码哈希本次未核验，不把开发环境源码版本推断为生产运行版本。

### 2.2 代码路径

- `wd_agent/models/agent_runtime.py::_describe_model()` 先调用 `_model_for_read(model_name)`，再返回字段信息及 `navigation_actions`。
- `_model_for_read()` 调用 `wd.agent.access._check_model_operation_fresh(model_name, "read")`，当前用户没有目标模型的 Agent 读取授权时，元数据不会返回。
- `_mapping_navigation_actions()` 当前遍历 `kind=mapping`、`visibility=public`、`active=True`、有当前发布版本的 Catalog 记录，按 `model_hints` 匹配目标模型并解析 `wd_agent_actions`。
- 解析继续验证 XML ID 格式、记录指向 `ir.actions.act_window`、Action `res_model` 与目标模型相同、Action 启用、支持 Form 且满足 Action groups。解析器只读取 Mapping 明确声明的 XML ID；不提供通用 Action 模型读取 Function。
- Dispatcher 对 `describe_model` 的调用参数不含 Knowledge mode/Manifest。知识解析器中的 Auto、Manual、All 分支负责决定知识正文注入，不参与 `_mapping_navigation_actions()`。

关键源码位置：[`agent_runtime.py`](../../wd_agent/models/agent_runtime.py#L1410)（`_describe_model`）、[`agent_runtime.py`](../../wd_agent/models/agent_runtime.py#L1427)（当前 resolver）、[`knowledge_catalog.py`](../../wd_agent/models/knowledge_catalog.py#L43)（现有 Mapping/Skill Catalog 模型与 `model_hints`）、[`knowledge_catalog.py`](../../wd_agent/models/knowledge_catalog.py#L89)（Skill→Mapping 关联字段）、[`hooks.py`](../../wd_agent/hooks.py#L7) 与 [`knowledge_catalog.py`](../../wd_agent/models/knowledge_catalog.py#L433)（首装静态知识同步）。

### 2.3 当前分散的 Action 定义

仓库静态 Markdown 中的 `wd_agent_actions` 当前位于：

| 文件 | 模型 | 现有 Action XML ID |
|---|---|---|
| `wd_agent/mappings/inbound_order.md` | `world.depot.inbound.order` | `worlddepot.action_inbound_order`; `stock_barcode_lite.action_stock_barcode_lite_sunrise_inbound_order` |
| `wd_agent/mappings/outbound_order.md` | `world.depot.outbound.order` | `worlddepot.action_outbound_order`; `stock_barcode_lite.action_stock_barcode_lite_sunrise_outbound_order` |
| `wd_agent/mappings/stock.md` | `stock.picking` | `stock.action_picking_tree_all` |

开发环境曾验证这些分散配置可解析；该证据不代表生产 Catalog 已导入相同版本。Knowledge Catalog 的 `mapping_ids` 是 Skill 到 Mapping 的关联，不适用于 Mapping 之间关联；独立 Mapping 不需要关联任何 Skill。

## 3. 目标结构

新增一个现有 Catalog 类型的公共 Business Mapping：

- **Code：** `mapping.navigation_actions`
- **Kind / Visibility：** Business Mapping / Public
- **Model Hints：** 留空。每个 `wd_agent_actions` 条目中的 `model` 是具体适用模型；该映射不依赖代码内模型白名单或维护一份重复模型清单。
- **Skill 关联：** 空；不建立 Skill 关联模型或关系
- **正文：** 单一 `wd_agent_actions` JSON 块，包含上表五个既有 XML ID、目标模型及场景名

从 inbound、outbound、stock 三个 Mapping 源正文移除 Action 块及重复的 Action 说明；保留各自的模型语义、关系、业务口径等内容。

`describe_model` 对目标模型仍先执行当前用户模型读取授权，再从唯一 `mapping.navigation_actions` 记录加载 Action 列表。解析器只消费该 Mapping 的已发布正文，并复用现有 JSON 解析、XML ID 解析、Action 类型/模型/启用/Form/groups 检查及去重逻辑。不得再回退扫描业务 Mapping，避免双来源和重复条目。运行时代码只固定中央 Mapping 的稳定 code，不得硬编码其模型或 Action 清单。以后新增模型或 Action，只编辑并发布中央 Mapping 正文即可；无需修改源码、`model_hints` 清单或 Skill 关系。

返回结构可保留现有 `mapping_code` 字段，值固定为 `mapping.navigation_actions`；Function 名称、输入 Schema、已有 Action 校验语义及 URL 生成机制不变。

## 4. Knowledge Catalog、发布与迁移

### 全新安装

将 `mapping.navigation_actions.md` 加入现有静态 Mapping 清单，由既有首装 Hook 将其创建为初始已发布的公共 Mapping。三份业务 Mapping 静态正文同时使用已清理版本。

### 已有环境升级（冻结顺序）

模块升级不负责直接改写管理员维护的已发布 Knowledge 正文。当前 `post_init_hook` 只在安装时导入静态知识；静态迁移遇到已存在但内容不同的代码时记录 conflict 并保留 Catalog 原文。故已有环境采用现有 Knowledge Transfer v1：

1. 先用 Knowledge Transfer 导入并发布中央 `mapping.navigation_actions`，`model_hints` 保持空白。旧 Runtime 按 `model_hints` 过滤，因而中央映射在模块升级前不会与旧配置重复暴露。
2. 升级模块，使 Runtime 切换到只读取中央 Mapping 的实现。
3. 最后通过 Knowledge Transfer 导入、审核并发布清理过的 inbound/outbound/stock 三个 Mapping，移除旧 `wd_agent_actions` 正文。
4. 在升级环境用 `describe_model` 验证任意映射模型的 Action 列表及当前用户权限行为。

交付 ZIP 可同时携带四个对象。执行上述已有环境顺序时，管理员先导入/发布中央对象；完成模块升级后，再导入/发布三个清理后的业务 Mapping。不要在模块升级前发布包含模型提示的中央 Mapping。

导入不自动发布；现有映射版本在管理员发布前继续保持原状。无需向任何 Skill 关联该 Mapping。

## 5. 安全与知识模式

- Action 数据只是导航元数据；Action ID 不构成业务记录读取授权，也不执行 Action。
- 沿用 `_model_for_read()` 的当前用户 Agent Object Access 检查及 Odoo 原生权限边界。
- XML ID 必须来自已发布的受信任公共 Mapping；只解析明确声明的既有 Action，不根据用户文本搜索或创建 Action。
- Action 仍须通过现有类型、目标模型、启用状态、Form 支持及 groups 检查。失效或无权限 Action 被过滤。
- Auto、Manual、All 和没有选择 Skill 时，给定同一用户、目标模型及 Catalog 发布状态，`navigation_actions` 应相同。Skill 仍可提供业务语义，但不授予 Action 探查或记录访问权限。
- 不改变 Base URL、URL 列、URL widget、Dataset 只读性、Dataset Owner/Run/TTL、ACL、Record Rules 或其他 Object Access 规则。

## 6. 定向测试计划

复用现有 `test_result_string_and_url.py`、知识选择测试及 Knowledge Transfer 测试；新增/调整测试覆盖：

1. 仅有中央 `mapping.navigation_actions` 时，条目显式声明的模型可解析多个场景 Action；测试夹具用一个当前实现没有硬编码的模型（例如 `product.template`），证明新模型 Action 可通过 Mapping 发布生效。
2. Auto、Manual（未选 Skill）、Auto + Manual、All 及未选择 Skill 下对同一模型调用 `describe_model`，返回的 Action JSON 一致。
3. 业务 Mapping 即使夹带旧 `wd_agent_actions`，运行时也不读取；单一来源不会产生重复条目。
4. 中央 Mapping 不存在、未发布、停用或不含目标 `model_hints` 时返回空 Action 元数据。
5. 复用既有拒绝用例：未知/格式错误 XML ID、非 Window Action、`res_model` 不符、停用、无 Form、Action group 不满足均不得返回。
6. 目标模型读取授权撤销后，`describe_model` 不泄露字段或 Action；Action 元数据不得使用户获得目标记录读取权限。
7. Knowledge Transfer 包含新增 Mapping 与三个更新 Mapping；导入仅产生 Draft，不自动发布。复用现有 ZIP 格式、导入预览及权限测试，不重复验证无关生命周期路径。

不调用真实 LLM，不访问/修改生产环境，不改数据库配置。人工完整任务验收如需真实生产发布，另由管理员按部署安排执行，不属于本只读设计阶段。

## 7. 架构原则对照

| 原则 | 设计判断 |
|---|---|
| NP-04 / NP-05：企业知识显式、独立复用 | 符合。Action 元数据集中在可版本化公共 Mapping，不堆进 Runtime Prompt，也不依赖某个 Skill。 |
| NP-07：不过度建设知识平台 | 符合。复用现有 Catalog、Mapping、发布和 Knowledge Transfer，不加模型、分类体系或审批流程。 |
| NP-10：复用 Odoo 原生能力 | 符合。通过现有 ORM、XML ID、Window Action 和权限机制完成。 |
| NP-21：区分单次任务失败 | 符合。依据生产 Catalog 内容和源码确认配置路径；未将助手文字单独当成服务端授权故障。 |
| NP-24：复用已验证机制 | 符合。沿用现有 `describe_model` 入口、Action 验证函数及既有测试，只改变知识源。 |
| NP-27：不增设工程/运行门禁 | 符合。无架构审批平台、额外 Function 或 Runtime 门禁。 |

## 8. 未解决/待确认

- 需评审确认中央 Mapping code `mapping.navigation_actions` 及五个场景名称是否采用。
- 实施时需检查生产各 XML ID 在目标环境确实存在且对应 Action 仍有效；本阶段没有用生产权限或源码探测 Action 记录。
- 生产当前 Action 元数据原始 Function 返回未采集；本结论依据助手回复及 Catalog 已发布正文缺少配置块，作为高可信配置原因而非已捕获的 Runtime JSON 证据。

Knowledge Transfer 已有路径证据：[`knowledge_transfer.py`](../../wd_agent/models/knowledge_transfer.py#L121) 将公共 Mapping 作为独立对象导出；[`knowledge_transfer.py`](../../wd_agent/models/knowledge_transfer.py#L471) 导入时创建 Draft 并要求管理员发布。现有定向 Action 测试在 [`test_result_string_and_url.py`](../../wd_agent/tests/test_result_string_and_url.py#L215) 与 [`test_result_string_and_url.py`](../../wd_agent/tests/test_result_string_and_url.py#L346)。

本设计已于 2026-12-21 评审通过并冻结。实施限于本设计和 [CC-ACTION-MAPPING-01 v1.0](CC-ACTION-MAPPING-01-v1.0-Frozen.md)，不修改生产环境，不调用真实 LLM，不提交 Git。
