# CC-M3-05 — 业务根记录嵌套 JSON 数据交付 v0.1

| 字段 | 值 |
|---|---|
| 状态 | **DRAFT — 待上游 TDD / Plan 修订、负责人冻结评审；未授权编码** |
| 模块 | odoo18e_llm / office_engine_m3 |
| 目标 | 复用现有 Collector 完成权限内完整分页和显式关系收集，组装业务根记录中心的嵌套 JSON，通过现有 Route B 文件输入 Hosted Code Interpreter，并去除不必要的重复数据投影。 |
| 日期 | 2026-11-26 |
| 架构决策 | 负责人已批准以通用根中心嵌套 JSON 作为 Provider 数据交付结构。 |
| 授权 | 本 Draft 不构成冻结、编码、数据库操作、Provider 调用或 Git 授权。 |

> **上游冲突：** 冻结 M3 TDD v0.4 / Implementation Plan v0.3 将 handoff 格式列为未决、关系读取限定为单跳，不能直接支撑本方案。TDD v0.5/v0.6 仍为 Draft。先修订并冻结上游基线，再冻结本 CC 并另行授权实施。

## 0. 文档治理

本 CC 只界定执行范围，不重新比较技术路线，也不重写 SRS / TDD。

职责边界：本地确定性程序负责 ORM 数据读取、完整分页、显式关系查询和嵌套组装；Hosted Code Interpreter 负责业务计算、汇总、分析和 Excel 创建 / 修改。不得开发本地业务规划器、Excel Writer、报表引擎或复杂计算器。复用现有 office Tool、export_records、Route B、Adapter、Candidate 生命周期。不新增公开 Tool、业务模型、持久化关系图模型或额外校验门禁。

## 1. 变更概述

当前 Collector 产生 flat root / relations / pairs，data_handoff 又生成含重复来源数据的 provider_projection；当前关系计划只表达 root 的直接关系。负责人已批准改用单份根记录中心嵌套 JSON。本 CC 将路线落实到现有 Schema、Collector、Handoff 和回执链路。完整业务 UI HVR 归 CC-M4-05；本 CC 只做自动化和真实 Provider 组件集成。

## 2. 上游基线与追溯

| 文档 / 约束 | 当前状态与本 CC 的处理 |
|---|---|
| M3 SRS / DDD | 经负责人裁定 N/A；不增加业务规则或领域模型 |
| M2 SRS v1.1.0 / M2 TDD v2.1.0 及批准修订 | 冻结；保持 Route B、Candidate / Accept / Reject / Finalize、Current、版本及 SHA |
| M3 TDD v0.4 / TDD-M3-003 | 冻结历史有效基线；API-HANDOFF-001 尚未选格式，关系能力为单跳，与本次决策有冲突 |
| M3 Plan v0.3 / PLAN-M3-003 | 冻结历史有效计划；未列本 CC，需版本化修订 |
| M3 TDD v0.5/v0.6 | Draft，不作为冻结权威 |
| CC-M3-04 JSON 文件交付 | 记录现有 supplemental input_files → Files API → container.file_ids 路径；复用该路径，不修改上游公共接口 |
| M3-REQ-03/06，T-M3-DATA-001/002/003/004 | 完整交付、通用性、Hosted CI 产出、完整性 / freshness 边界；沿用原语义 |

### 2.1 两轮 A/B TV

| 证据 | 实际结果 | 限制 |
|---|---|---|
| TV_Data_Handoff_AB_20261126.md | A/B 各三次真实 Hosted CI 执行，六次业务数据均通过 Oracle；A 完整格式验收 2/3，B 3/3 | 支持 B 可真实读取及产出；不说明 A 不能正确产出 |
| TV_Data_Handoff_AB_20261126_Round2.md | 同一工作簿、225 张订单和 4,547 条关系明细，A/B 各三次均逐单通过 Oracle；B 在此样本的 JSON 少 58.6%、平均输入 Token 少 71.2%、CI 调用少 17.6%、端到端耗时少 10.6% | 每组仅三次，耗时区间重叠；不是普遍性能保证 |
| 关系覆盖 | 验证了根订单 → Many2one 拣货单 → One2many 明细 → Many2one 目标位置的混合嵌套链 | 未覆盖 Many2many 全部行为和其他组合；由 CC 自动化验证，不重做路线 TV |

### 2.2 源码现状

- office_engine_m3/models/llm_tool.py：collections 当前描述 root 的直接关系。
- office_engine_m3/services/dataset_collector.py：支持直接关系类型及分批读取，拒绝嵌套 x2many，输出 flat root / relations / pairs。
- office_engine_m3/services/data_handoff.py：build_provider_instruction 将数据写入 dataset.json 后再构造 provider_projection，重复表达来源数据。
- office_engine_m3/models/llm_thread.py：Agent 指引说明直接关联数据依赖，未定义多层计划。
- office_engine_m3/services/export_orchestrator.py：已连接 Collector、Handoff、Route B、回执和 Candidate；本 CC 沿用。

以上为源码观察，不代表新行为已实现或通过。

## 3. 范围冻结

### 3.1 范围内

1. 扩展现有 export_records 计划，表达从业务根记录出发的显式、有限关系图；支持 Many2one、One2many、Many2many 及多层混合。
2. 通过 Registry 校验每条关系边的字段、类型、comodel 和适用的 inverse；只读取计划明确声明的数据，不自动遍历关系图。
3. 在当前用户 ORM 权限环境下完成 root 和各层的完整分页 / 批量读取，按真实记录 ID 组装嵌套 JSON。
4. 经现有文件传输路径只交付一份 canonical dataset.json；移除 provider_projection 和其他重复的完整 flat 投影，不保留 A/B 运行开关或长期并行路线。
5. 将既有 receipt 的 identity / relation coverage / file digest 适配到嵌套结构，不新增验证类别或门禁。
6. 更新 Agent 规划指引，使用户要求的输出字段和计算依赖映射到 root 或明确关系节点；Agent 负责规划，本地只执行计划。
7. 自动化、受影响 M2/M3 回归和真实 Provider Hosted CI 组件集成；合成数据 + 独立 Oracle。
8. 更新本 CC IHR、ATR、Final Report 和证据。

### 3.2 范围外

- 新 Tool、action、业务模型、持久化关系模型或第二套生产交付路线。
- 本地 Excel Writer、业务规划器、公式 / 报表计算器或语义验证器。
- 修改 Retriever 语义、用户查询范围、ACL / Record Rules / 字段权限、Provider 授权、Route B 或 Office 生命周期。
- 名称匹配关系、静默截断、额外权限 / 业务确认 / 完整性门禁。
- 重做 A/B TV 或真实业务 UI HVR；完整业务验收由 CC-M4-05 承担。

## 4. 变更边界

| 文件 | 允许修改 |
|---|---|
| office_engine_m3/models/llm_tool.py | 仅扩展同一 export_records 的关系计划 Schema |
| office_engine_m3/models/llm_thread.py | 更新既有规划指引以覆盖多层数据依赖 |
| office_engine_m3/services/dataset_collector.py | 复用 ORM / 分页 / 批量机制，实现显式关系图收集和根中心组装 |
| office_engine_m3/services/data_handoff.py | 生成单一 nested dataset.json，去掉重复 full-data projection，保留现有摘要和文件路径 |
| office_engine_m3/services/export_orchestrator.py | 仅为现有链路接线，不改生命周期 |
| office_engine_m3/tests/test_export.py 及相关测试 | 增补通用关系组合和回归测试 |
| CC 对应 IHR / ATR / FR 与证据 | 记录真实结果 |

不得整理或覆盖工作区中与本 CC 无关的既存改动。若超出以上范围，先做影响评审。

## 5. 必需行为变更

| 当前 | 目标 | ID |
|---|---|---|
| 关系计划只表达 root 的直接关系 | 同一 office 工具表达显式多层关系；旧一层调用继续兼容为 root 子节点 | CC-CHANGE-001 |
| Collector 输出 flat 关系和 pair | Collector 完整分页后按真实父子 ID 组装嵌套节点 | CC-CHANGE-002 |
| Handoff 另生成 provider_projection | 只交付 canonical nested dataset.json，不再附加一份完整 flat/projection 镜像 | CC-CHANGE-003 |
| Receipt 以单层 pair 描述关系 | 既有 receipt 能核对 root 和各计划关系边的覆盖及文件 SHA | CC-CHANGE-004 |
| Agent 指引只解释直接 collection | 输出依赖完整映射至显式关系节点，不由本地代规划 | CC-CHANGE-005 |

Schema key、envelope 和 receipt 精确字段由新版冻结 TDD 确定，本 CC 不越权固化。

## 6. 既有行为保留

| 行为 | 保留 ID |
|---|---|
| 单一 office Tool / export_records | CC-PRESERVE-001 |
| M2 不带 M3 数据文件时原 Route B 请求不变 | CC-PRESERVE-002 |
| Candidate、Accept、Reject、Finalize、Current、版本 / SHA 不变 | CC-PRESERVE-003 |
| 所有关联读取遵循当前用户 ORM 权限，不使用 sudo | CC-PRESERVE-004 |
| 分页、排序、现有预算和失败行为不变，不静默截断 | CC-PRESERVE-005 |
| freshness 与 completeness 分离，不默认 Accept 前重查 | CC-PRESERVE-006 |
| 新建 / 修改工作簿沿用现有 Route B | CC-PRESERVE-007 |

## 7. TDD 防护栏

引用冻结 TDD v0.4 编号；新版 TDD 如调整，以批准版本为准。本 CC 不新增运行时门禁。

| 防护栏 | 本次落实 | 测试 |
|---|---|---|
| T-M3-DATA-001 | 完整分页、身份关系覆盖、单份 handoff | CC-TEST-002–009 |
| T-M3-DATA-002 | Hosted CI 生成 Excel，本地不作业务计算 | CC-TEST-010 |
| T-M3-DATA-003 | 使用现有完整性及失败语义 | CC-TEST-009 |
| T-M3-DATA-004 | 保持事务读视图和 freshness 语义 | CC-TEST-011 |
| T-M3-SEC-001 | 当前用户权限应用于每层 ORM 查询 | CC-TEST-007 |

## 8. 数据 / 迁移

不改数据库 schema、不新增模型。新导出使用新版 nested dataset schema，版本由新版 TDD 固化。历史 Candidate、附件和 receipt 不迁移或删除；须验证现有版本服务仍可读。回滚通过恢复代码停止写新格式，不改写历史附件；若旧版不能读取新 receipt，先解决并测试。

## 9. API / 集成影响

- 同一 office.export_records 扩展关系计划以表达父节点和边；兼容旧的一层 collections 调用。
- Many2one 嵌为单值或 null，One2many / Many2many 嵌为数组；节点保留 Odoo ID。具体 JSON 契约由新版 TDD 定义。
- 复用 supplemental input_files → Files API → container.file_ids；M3 每次只交付一份 canonical dataset.json。
- input_text 只含用户任务及必要文件引用 / 读取说明，不含完整业务数据或第二份 projection。
- Hosted CI 执行业务计算、分析和 Excel 生产；本地负责获取、分页、关系组装及现有客观完整性检查。

## 10. 安全 / 权限

root 和所有关系查询均使用当前用户、当前公司 ORM 环境；不使用 sudo。Collector 只读取 Agent 明确计划的字段和关系，Registry 只用于校验，不授予扩读权限。Provider 文件限于该任务已授权的数据。无新增权限层、业务确认或完整性门禁；沿用现有预算、文件 / 数据完整性和用户确认机制。真实 Provider 组件测试只用合成数据。

## 11. 测试契约

以下均为计划，状态 NOT RUN。真实 Provider 组件通过不等于 Agent 自主规划或完整业务 HVR。

| ID | 验收目标 | 通过条件 |
|---|---|---|
| CC-TEST-001 | Schema 与兼容性 | 旧一层调用等价；无效 parent / field / comodel / inverse / key / graph 在业务记录查询前按现有错误语义拒绝 |
| CC-TEST-002 | Many2one | 单对象按 ID 嵌套，空关系保留 null，不以名称代替身份 |
| CC-TEST-003 | One2many | 依据 Registry inverse 分组；空集合、多子项及父子身份正确 |
| CC-TEST-004 | Many2many | 所有父子关联边保留；共享 child 不因全局 ID 去重而丢关系 |
| CC-TEST-005 | 多层混合 | 合成三层以上路径组合多种关系类型；只取显式计划关系 |
| CC-TEST-006 | 分页 / 批量 | root 与每层关系跨页仍完整；稳定排序、identity / edges 核对；不形成逐父 N+1 查询 |
| CC-TEST-007 | 权限 | 普通测试用户的每层 ORM 查询均不 sudo；不可见数据不被提权读出 |
| CC-TEST-008 | 单份 handoff | JSON 可解析；不再附加 provider_projection 或第二份完整 flat 镜像。共享关系记录在不同父节点下的出现必须保留真实边，不得为去重丢关系；文件 bytes/SHA 与实际 Route B 输入一致 |
| CC-TEST-009 | 完整性故障 | 任意层查询失败、身份 / 计数不符或 digest 错误均按现有机制失败，不冒充完整 Candidate、不推进 Current |
| CC-TEST-010 | 真实 Provider 组件集成 | 真实 Provider/Hosted CI 从挂载的合成 nested JSON 读取多层混合关系并产出 XLSX；独立 Oracle 核对根身份、字段、关系和合成任务结果。记录实际请求关联、执行代码、Token、调用数、时延、XLSX SHA 和清理结果 |
| CC-TEST-011 | 受影响回归 | M2 Route B create/edit、旧 root-only / one-hop M3 export、文件传输和 Candidate 生命周期受影响测试通过；报告测试范围及未运行项 |

Provider / 模型在实施授权后按开发测试环境核实并记录。Oracle 结果不得注入 Agent。无需重做路线 TV。

## 12. 停止条件 / 升级

1. 上游 TDD / Plan 未修订冻结，不进入实施。
2. 不退回完整数据 input_text，不保留 flat / nested 长期并行生产路线；若既有文件通道不足，提交影响评审。
3. 需要新增 Tool、模型、上游公共接口、M2 生命周期、业务规则或额外门禁时停止评审。
4. 无法证明权限内关系完整或分页完整时不得报告通过，不用名称猜配或忽略关系。
5. 单项失败不阻断独立测试；保留失败证据，最小修复后复测受影响范围。

## 13. 完成定义

新版 TDD / Plan 已批准冻结；本 CC 已冻结并取得独立 Coding Authorization；CC-TEST-001–011 有实际结果，强制自动化、受影响回归和真实 Provider 组件集成通过；IHR / ATR / FR 与证据一致；提交负责人关闭评审。完整业务 UI HVR 不在本 CC 内，归 CC-M4-05。本 Draft 不授权实施或 Git 操作。

## 14. 追溯矩阵

| 上游 | CC 落地 | 验收 |
|---|---|---|
| M3-REQ-03 | CC-CHANGE-001–004，CC-PRESERVE-005 | CC-TEST-001–010 |
| M3-REQ-06 | CC-CHANGE-001/005，CC-PRESERVE-001/002 | CC-TEST-001/011 |
| T-M3-DATA-001/002/003/004 | CC-CHANGE-002–004，CC-PRESERVE-003/005/006 | CC-TEST-002–011 |
| T-M3-SEC-001 | CC-PRESERVE-004 | CC-TEST-007 |
| M2 生命周期 | CC-PRESERVE-003/007 | CC-TEST-009/011 |

## 附录 A — 决策

| ID | 决策 | 依据 / 边界 |
|---|---|---|
| CC-DEC-001 | Provider 数据使用单份根中心嵌套 JSON | 负责人批准；两轮真实 A/B TV 支持。Schema 细节由新版 TDD 固化 |
| CC-DEC-002 | 复用现有 Collector / Handoff / Tool / Route B / 生命周期 | 最小必要改造；不建第二路线 |
| CC-DEC-003 | 本地获取与关系组装，Hosted CI 做业务计算及 Excel | 保持 Route B；Oracle 只用于测试核验 |

## 附录 B — 设计宪法自检

P01–P03：完成用户任务且保留用户业务决策权。P04–P05：不新增业务限制或门禁。P06：工程过程留作工程证据。P07：本地确定性程序读写结构化数据，Hosted CI 执行业务计算及 Excel。P08–P09：已有两轮真实 TV 支持路线选择，不重做比较；未覆盖关系组合如实纳入测试。

## 附录 C — 版本历史

| 版本 | 日期 | 状态 | 说明 |
|---|---|---|---|
| v0.1 | 2026-11-26 | Draft | 根据负责人路线决策及两轮 A/B TV 起草；等待上游修订评审 |

