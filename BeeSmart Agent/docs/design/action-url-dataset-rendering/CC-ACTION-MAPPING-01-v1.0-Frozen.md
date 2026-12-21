# CC-ACTION-MAPPING-01 — 独立公共 Action Mapping

版本：v1.0 Frozen  
状态：已批准实施  
冻结日期：2026-12-21  
关联方案：[独立公共 Action Mapping 最小改造方案 v1.0](Action-Mapping-Decoupling-Design-v1.0-Frozen.md)

## 1. 目标

将 Agent `describe_model` 使用的导航 Action 配置从多个业务 Mapping 集中迁移到独立公共 Business Mapping `mapping.navigation_actions`。中央 Mapping 必须覆盖任意符合当前授权与 Action 校验规则的业务模型；不得在源码硬编码模型或 Action 清单。后续新增导航项仅更新并发布该 Mapping，无需改代码或关联 Skill。Action 探查不依赖 Skill Selection 或 Knowledge Manifest，并继续受当前用户模型读取授权及现有 Action 有效性校验约束。

## 2. 当前基线及问题

- `describe_model` 已独立于 Knowledge Manifest 解析 Action；当前模式差异不是源代码调用链的依赖。
- Action 数据分散在 `inbound_order.md`、`outbound_order.md`、`stock.md`。
- 本次只读查看的生产 Catalog 中，`mapping.outbound_order` v1 与 `mapping.stock` v1 没有 `wd_agent_actions`；生产用户 Run 成功创建 228 行 List View，但链接缺少 Action 元数据。该配置状态能够解释现象；未取得原始 Function 返回值。
- 此 CC 以同一个运行时解析入口和单一发布知识源消除配置分散及版本落差，不把业务 Skill 设为 Action 探查的承载物。

## 3. 批准后实施范围

1. 新增 `mapping.navigation_actions` 公共 Mapping，`model_hints` 留空；适用模型只由正文中 `wd_agent_actions` 条目声明，与任何 Skill 无关联。
2. 将现有五条 XML ID Action 配置迁入该 Mapping：入库常规/SUNRISE、出库常规/SUNRISE、通用 Picking。
3. 从 inbound/outbound/stock 三个业务 Mapping 移除重复 Action 块，保留其业务内容。
4. 修改 `_mapping_navigation_actions()` 只读取该指定 Mapping。保留现有解析器与校验；Auto、Manual、All、无 Skill 选择均走同一结果。
5. 更新静态首装 Knowledge seed、Knowledge Transfer v1 ZIP 资产、SRS 与 TDD，说明新数据组织和已有环境发布步骤。
6. 执行受影响的定向自动化测试并提交实施报告。不得在本 CC 中改生产 Catalog。

## 4. 明确不做

- 不新增 Knowledge 模型、Action 模型、Skill 关联表、Function 或管理界面。
- 不向 LLM 开放 `ir.actions.*` 通用 ORM/RPC 读取，不创建或执行 Action。
- 不改变 Object Access、Capability、ACL、Record Rules、Action groups、Dataset 或 URL 行为。
- 不修改业务 Skill 正文、业务查询口径、生产权限或生产数据。
- 不调用真实 LLM，不做完整历史安全测试矩阵，不重构 Runtime。

## 5. 定向验收条件

### 自动化

- 中央 Mapping 是运行时唯一 Action 配置来源；旧业务 Mapping 中的同名块不被扫描。
- 三种模型的 Action 场景解析正确，且每条 Action 通过 XML ID、Window Action 类型、`res_model`、active、Form 和用户 groups 检查。
- Auto、Manual、All、未选 Skill 的 `describe_model.navigation_actions` 相同。
- 测试映射条目新增一个非当前三模型的合法业务模型与 Action；只改变并发布 Mapping 内容，不改运行时代码或 Skill，运行时即可返回该 Action。
- 未发布/停用/缺失中央 Mapping 时不提供 Action；目标模型读取权限撤销时拒绝 `describe_model`。
- Knowledge Transfer ZIP 可包含四个 Mapping；导入为 Draft，不自动发布。
- 已有 Action/权限拒绝测试保持通过；不降低模型读取或记录访问权限。

### 交付

- 实施文件清单、最小改动说明、定向自动化测试结果。
- Knowledge Transfer ZIP 清单及已有环境管理员导入/发布说明。
- SRS/TDD 修订记录及与现有 SRS 安全边界一致性说明。
- 不进行生产修改；生产发布和新环境用户验收由后续单独安排。

## 6. 发布与迁移边界

全新安装由当前静态 seed 首装机制提供中央 Mapping 和清理后的业务 Mapping。已有环境严格按以下顺序发布：**先发布中央 Action Mapping（保持 `model_hints` 为空）→ 再升级模块 → 最后通过 Knowledge Transfer 发布已清理旧 Action 块的 inbound/outbound/stock 业务 Mapping。** 这确保升级前旧 Runtime 不扫描中央 Mapping；升级后新 Runtime 只读取中央 Mapping；最后清理历史重复定义。升级不直接覆写管理员 Catalog。Knowledge Transfer v1 ZIP 包含中央 Mapping 和三个清理后的业务 Mapping，目标管理员按阶段导入/发布。该流程不改变业务记录或授权。

## 7. 架构治理核对

本 CC 符合 ERP Agent Negative Architecture Principles v1.3 的 NP-04/05（显式、可复用知识）、NP-07（复用现有知识目录）、NP-10（复用 Odoo ORM/XML ID）、NP-21（按证据区分任务失败与工程问题）、NP-24（复用既有解析和测试）、NP-27（不增设审批门禁）。方案不引入被排除的知识图谱、独立 Action 注册平台、运行时模式或通用 Action API。

## 8. 评审及冻结状态

本契约已获用户评审通过并冻结，授权按批准范围实施代码、Knowledge Transfer 资产、SRS/TDD 与定向自动化测试。没有授权生产环境写入、真实 LLM 调用或 Git 提交。
