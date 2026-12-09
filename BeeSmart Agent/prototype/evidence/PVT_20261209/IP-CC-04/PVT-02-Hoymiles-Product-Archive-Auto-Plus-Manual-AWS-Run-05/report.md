# PVT-02 Run 05 执行报告

## 结论

Agent 任务已完成并交付原生 List View；`create_recordset_view` 技术调用链成功。用户已确认本次 List View 业务数据正确，正式判定 PVT-02 业务 PASS 并关闭。

本轮存在重要配置偏差：五份 Skill 的首次 Catalog 发布操作虽然在 Odoo Shell 中返回成功，但事务未提交。Run 05 的 Knowledge Manifest 证明，本轮模型实际收到的是先前发布版本。任务结束后，五份 Skill 已通过 Knowledge Catalog 发布动作重新发布并确认提交，旧版本均保留在历史记录中；这项补正不会改变本轮已经记录的 Manifest 或模型输入。没有重新提交任务，也没有重试。因此，本轮不能作为“加载更新后的五份 Skill”的完整验收结果。

## 环境与提交

- AWS 独立测试实例：数据库 `odoo18e_llm`，PostgreSQL `127.0.0.1:5555`，Odoo `127.0.0.1:8091`。
- 8069 端口的独立 `ginlong` 实例未停止、未升级、未修改。
- 测试数据库中的 `wd_agent` 已升级并确认为 `18.0.1.0.17`。
- 模型为 `gpt-6-luna`（GPT-6 Luna）。
- Thread `23393`；Message `226`；Run `c14083cbff1346e2be6987b4be4ffb78`。
- 知识模式为 **Auto + Manual**。真实 UI 中只手工勾选了 Inbound Order Skill 和 Outbound Order Skill。
- 用户提示词从 Run 04 的 `user-prompt.txt` 直接载入；与 Run 04 原文逐字节比较一致。
- 只提交一次，没有补充技术提示，也没有在模型执行期间人工干预。

## Runtime Function 暴露情况

升级后的 Runtime 暴露三个 View Function：`create_model_view`、`create_recordset_view`、`create_dataset_view`。旧 `create_view` 未暴露。本轮模型最终通过 `create_recordset_view` 合并 Recordset 并创建 List View。

## Run 实际加载的 Knowledge Manifest

Manifest 写入 Message 和事务外 Runtime 日志均成功。

- Manifest SHA-256：`3897a8026356bfb16ac701c042c437fb80e9ed62ba7e95021c3c90018adb2eb9`
- Knowledge Block SHA-256：`09554be51a0ef21254d68c091973b2d7a23f644a78f27924b3124386d1b68f2b`

本轮实际注入的版本如下：

| Knowledge | Run 05 实际版本 | 选择来源 |
|---|---:|---|
| Contact Mapping | v1 | Auto |
| Inbound Order Mapping | v1 | Auto、兼容选择规则、Inbound Skill 关联 |
| Outbound Order Mapping | v1 | Auto、兼容选择规则、Outbound Skill 关联 |
| Product Mapping | v1 | Auto |
| Stock Mapping | v1 | Auto、Stock Skill 关联 |
| Inbound Order Skill | v2 | Manual、Auto |
| Outbound Order Skill | v1 | Manual、Auto |
| Stock Skill | v1 | Auto |

Project 和 Package Skill 未被选择或加载。任务结束后发布并提交的当前版本为：Inbound v3、Outbound v2、Project v2、Stock v2、Package v2。旧版本保留为 History。详见 [Catalog 版本发布记录](catalog-publication.json)。**新版本没有进入本轮的模型输入。**

## Responses 与 Function Calling

| Responses 请求 | 输入 / 输出 / 缓存 Token | API 耗时 | 输出与继续原因 |
|---:|---:|---:|---|
| 1 | 22,303 / 719 / 0 | 12.338 秒 | 调用一次 `describe_model`，并分别查询入库、出库、正数库存来源各一次，得到本地 Recordset 引用；下一请求使用这些引用创建合并视图。 |
| 2 | 23,497 / 195 / 22,300 | 9.170 秒 | 调用 `create_recordset_view`；视图创建成功并返回 Action 链接和数量；下一请求向用户交付结果。 |
| 3 | 23,797 / 81 / 23,494 | 12.586 秒 | 返回最终 List View 链接；此后没有新的模型请求。 |

汇总：**3 次 Responses、5 次 Function Calling、69,597 输入 Token、995 输出 Token，其中缓存输入 45,794 Token**。Runtime 总耗时 **39.819 秒**。Responses 请求耗时合计 **34.094 秒**；本地 Function 执行耗时合计 **3.720 秒**。约 **2.005 秒**用于 Manifest 解析、Runtime 开销及流式/工具协调。Runtime 日志没有提供 API 费用。

### Function Calling 明细

| 序号 | Function | 实际操作 | 返回结果 | 工具耗时 |
|---:|---|---|---|---:|
| 1 | `describe_model` | 查询 `product.product` 的 `default_code`、`name`、`categ_id`、`uom_id`、`barcode`、`weight`、`volume`、`hs_code`、`active`。 | 确认字段及两个 Many2one 关联；没有读取业务记录。 | 12 毫秒 |
| 2 | `search_records` | 入库托盘产品模型；Domain 为 `type=inbound`、订单状态不等于取消、`project.owner.name ilike Hoymiles`、产品存在；使用本地 `result_field=product_id`。 | 839 条来源记录 → 127 个产品 Recordset 引用。 | 32 毫秒 |
| 3 | `search_records` | 出库订单产品模型；对应出库类型、未取消状态、项目货主条件、产品存在；使用本地 `result_field=product_id`。 | 2,951 条来源记录 → 116 个产品 Recordset 引用。 | 59 毫秒 |
| 4 | `search_records` | `stock.quant`；`owner_id.name ilike Hoymiles`、`quantity > 0`、产品存在；使用本地 `result_field=product_id`。 | 120,282 条来源记录 → 120 个产品 Recordset 引用。 | 3,588 毫秒 |
| 5 | `create_recordset_view` | 合并三个 Recordset 引用，目标模型 `product.product`；应用 `active=true`，展示八个指定字段，按 `default_code asc` 排序。 | 创建原生 List View；工具返回 `record_count=129`、Action 1203。 | 29 毫秒 |

完整脱敏请求记录、工具 Schema、可见模型输出、调用参数和返回结果、事件时间、Token 及工具耗时见 [Runtime Trace](runtime-trace.jsonl)。Runtime 日志对原生 Conversation 内容执行脱敏；准确的用户任务单独保存在 `user-prompt.txt`。前两次 Responses 输出中的 reasoning 是加密载荷，本报告只按可见 Function Calling 和输出重建链路，不推断隐藏推理。

## 调用链路与效率分析

- 没有调用 `discover_models`，也没有重复查询字段。一次 `describe_model` 确认了请求涉及的产品字段；Product Mapping 说明模型和关系，但没有列出这组字段。
- 三个来源模型各查询一次。模型使用 `result_mode=local` 和 `result_field=product_id`，结果留在 Odoo 本地为 Recordset 引用，最终选择了适配该引用类型的 `create_recordset_view`。
- 没有把完整业务记录或完整 ID 列表送入模型。工具返回的是引用、模型名、来源/结果数量、字段 Schema 及最终链接。
- 没有调用 Local Data Workspace 行投影或 Python 脚本。最大的本地操作是一次 `stock.quant` 搜索：处理 120,282 条来源记录并映射出 120 个产品引用，耗时 3.588 秒，是本轮主要的本地耗时；该查询没有重复执行。
- 最终视图的工具元数据报告了 129 条、八个指定字段和 `default_code` 升序。此数量属于工具交付信息，不是独立业务正确性核对。
- 没有运行 Oracle 或第二次业务查询。最终业务正确性由用户判断。

## List View 交付

Agent 返回：“已合并三个来源的产品并去重，仅保留有效产品档案，按产品编码升序排列。列表包含产品编码、名称、类别、计量单位、条形码、重量、体积和 HS Code；未展示订单或库存明细，也未计算库存数量。”

返回链接：[打开生成的 List View](http://127.0.0.1:8091/odoo/action-1203)。已通过真实 Odoo 浏览器打开，页面显示生成的 `product.product` List View。未核查记录集合、字段值或业务规则。

## 验收状态

- Runtime Function 暴露及 `create_recordset_view` 技术交付：**通过**。
- 真实 Odoo 浏览器打开链接：**通过**。
- 用户对本次业务数据的验收：**PASS；用户已正式关闭 PVT-02**。
- Run 使用本次更新的五份 Skill：**未满足**。实际 Manifest 显示旧版本，不能将本轮认定为使用新 Skill 的干净验收。
- 未重试。没有因模型输出修改代码、Prompt、Mapping、业务规则或 Tool Schema。

## 证据文件

- [原始用户任务](user-prompt.txt)
- [环境与调用前检查](preflight.json)
- [完整 Runtime Trace](runtime-trace.jsonl)
- [Run 实际 Knowledge Manifest](manifest.json)
- [结构化执行摘要](execution-summary.json)
- [AWS 部署与实例隔离说明](deployment-check.md)
- [模块升级日志](module-upgrade.log)
- [Catalog 版本发布及历史记录](catalog-publication.json)
- 浏览器截图：`before-send.png`、`knowledge-selection.png`、`after-send.png`、`final-response.png`、`list-view-opened.png`


## 用户验收与关闭（2026-12-09）

- 用户确认本次 PVT-02 List View 业务数据正确，正式判定业务 PASS 并关闭本轮 PVT-02。
- 保留本次运行的知识配置偏差：首次发布事务未提交，Run 05 Manifest 显示实际注入 Inbound v2、Outbound v1、Stock v1；任务后才发布 Inbound v3、Outbound v2、Project v2、Stock v2、Package v2。此次 PASS 不代表新 Skill 版本参与本轮验证。
