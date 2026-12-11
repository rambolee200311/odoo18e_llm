# IP-CC-04 — PVT-06 Manual 知识选择执行报告

## 结论

- **知识选择 UI 缺陷：已最小修复并通过真实浏览器回归。** Manual 模式勾选 Inbound Order Skill 后，原 `this.state` JavaScript 错误不再出现。
- **PVT-06 技术交付：PASS。** 单次提交完成 Agent Runtime 查询、Local Result 计算、原生 List View 创建；真实浏览器已打开 Action 1201。
- **业务结果：PASS。** 用户随后确认 List View 数据正确并正式关闭 PVT-06；开发侧未执行额外业务数据核对。
- 本报告是 PVT-06 首次实际提交。此前明确的前端错误发生在 Message 提交之前，未启动 Run；本次首次提交按用户补充的工程缺陷处理原则不计为重试。

## 缺陷原因与修复

Manual Skill checkbox 模板原先使用 `(ev) => onKnowledgeSelectionChange(document.id, ev)`。该箭头函数调用了未绑定的组件方法；方法读取 `this.state.knowledgeSelectionIds` 时 `this` 未定义，触发 `Cannot read properties of undefined (reading 'state')`。

最小改动是在 [Agent UI 模板](../../../../../wd_agent/static/src/xml/wd_agent_action.xml) 中显式通过组件实例调用 `this.onKnowledgeSelectionChange(...)`。`wd_agent` [manifest](../../../../../wd_agent/__manifest__.py) 版本升至 `18.0.1.0.16`，并通过真实 Odoo Apps 界面执行 Upgrade。没有改动 Runtime、Prompt、Mapping、Skill、工具 Schema 或业务规则。

项目 [AGENTS.md](../../../../../AGENTS.md) 已更新工程缺陷处理原则：已授权范围内明确可复现的工程缺陷可由 Agent 自主最小修复、定向验证并继续当前任务；架构、基础能力、知识内容、业务规则及范围变化仍须用户批准。

### 修复验证

- `git diff --check`：通过。
- Python AST 解析 `__manifest__.py`：通过；OWL XML 解析：通过。
- Odoo Apps Upgrade 后只读 ORM 查询确认 `wd_agent` 状态为 `installed`、版本为 `18.0.1.0.16`。
- 真实 Agent UI 切换 Manual 并勾选 Inbound Order Skill：成功，checkbox 处于 checked 状态且没有前端异常。
- 后续同一验证 Thread 成功创建 Message 并运行；详情见下文。
- 升级日志另含已有的 `column_reorder` 模型无表错误及 WorldDepot `@api.model create` 弃用告警；该第三方/业务模块问题已有历史记录，`wd_agent` 版本升级和 PVT-06 Runtime 均成功，本次未扩大范围处理。

## 固定用户任务

> 查询 名称包含Hoymiles的 客户 2026 年 9 月份已确认的正常入库订单的产品明细，以订单日期为准。  
> 显示入库订单号、客户参考号、订单日期、托盘号、托盘数量，单托盘产品编码、单托盘产品名称、单托盘产品订单数量及计量单位，数量小计=托盘数量*单个托盘上的产品订单数量  
> 按订单日期、订单号、托盘号及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

用户任务文本只提交一次，没有附加技术提示或人工修正查询参数。

## 环境与运行标识

| 项目 | 值 |
|---|---|
| Odoo / 数据库 | Odoo 18 CE，Docker 开发实例；`odoo18e_llm` |
| `wd_agent` | `18.0.1.0.16`，已安装 |
| 模型 | GPT-6 Luna (`gpt-6-luna`) |
| Thread / Message / Run | `23392` / `225` / `f2adb33197f4415d8a4ed4c61f7b3db0` |
| Run 开始 / 完成 | 2026-12-09 10:57:36.248 / 10:58:25.795 Asia/Shanghai |
| Runtime 总耗时 | **49.549 秒** |
| Responses 请求 / Function Calling | **6 / 7**（6 成功、1 失败） |
| 输入 / 缓存输入 / 输出 Token | **69,210 / 57,125 / 1,902**；缓存是输入子集 |
| Responses 请求耗时合计 | **47.442 秒** |
| 本地工具耗时合计 | **0.309 秒** |
| 记录 | [脱敏 Runtime Trace](runtime-trace.json)；[提交前任务与选择](before-send.png)；[修复后 Manual 选择](manual-selection-fixed.png) |

## Knowledge Manifest

首个 Responses 请求之前已完成知识解析，Message Manifest 写入成功；解析状态 `complete`，无 warnings。选择模式为 `manual`。

| 知识 | 版本 | 当前 Run 的来源 |
|---|---:|---|
| `skill.inbound_order` | 1 | Manual 显式勾选 Inbound Order Skill |
| `mapping.inbound_order` | 1 | 由 Inbound Skill 关联自动加载 |

- Manifest SHA-256：`7b19cae8a7e00a1a12169b0152747235e0241d90bd942284602ab75c318bcfd8`
- Knowledge Block SHA-256：`7f960c8e55e43d235f4b7a54d70913e89dcb90c446849e45e38fb2657774a277`
- Skill 正文 SHA-256：`d4ed268d06109d36158eb85942ffdc8e99bf98901ba88e50f94898677338ffb6`
- Mapping 正文 SHA-256：`686417c1e7387b47509e9014c5e651b046e5bee8fb045aa9a9d03a5a8b87d5cf`

## Responses 与 Function Calling 链路

每次请求的精确输入、可见输出、工具 Schema、Function 参数与返回值、Token 和耗时保存在 [runtime-trace.json](runtime-trace.json)。日志没有模型内部 reasoning 的明文；Trace 移除了不可见的加密 reasoning 内容。

| Responses | 输入上下文 | 可见输出 / 工具结果 | 输入 / 缓存 / 输出 Token | API 耗时 |
|---:|---|---|---:|---:|
| 1 | 固定用户任务、Manual Manifest、Inbound Mapping 和 Skill | `describe_model`：托盘产品子行字段 | 9,876 / 1,174 / 361 | 6.689 秒 |
| 2 | R1 字段元数据 | `search_records` 首次查询失败；源 `order` 使用关联路径排序 | 10,366 / 9,873 / 591 | 16.728 秒 |
| 3 | R2 工具错误反馈 | 三次 `describe_model`：托盘组、根订单、产品字段 | 11,002 / 10,363 / 233 | 4.719 秒 |
| 4 | R3 的字段元数据 | `search_records(result_mode="local")` 成功，51 行本地结果集及 Schema | 11,818 / 10,999 / 494 | 10.563 秒 |
| 5 | Local Result 引用、Schema、记录数 | `create_view` 成功，创建 Action 1201 | 12,904 / 11,815 / 140 | 4.150 秒 |
| 6 | View 创建结果 | 最终答复及 `/odoo/action-1201` | 13,244 / 12,901 / 83 | 4.593 秒 |

### 工具调用明细

| # | Request | 工具 | 参数 / 结果摘要 | 耗时 |
|---:|---:|---|---|---:|
| 1 | 1 | `describe_model` | `world.depot.inbound.order.products.pallet`：父托盘组、产品、单托产品数量字段 | 9 ms |
| 2 | 2 | `search_records` | Domain 为 Hoymiles、已确认、正常入库及 2026-09 日期范围；源排序含多层关联路径，失败 | 57 ms |
| 3 | 3 | `describe_model` | `world.depot.inbound.order.product`：订单关联、托盘号、托盘数、子行 | 6 ms |
| 4 | 3 | `describe_model` | `world.depot.inbound.order`：货主、日期、订单号、客户参考、状态、类型 | 11 ms |
| 5 | 3 | `describe_model` | `product.product`：编码、名称、单位 | 30 ms |
| 6 | 4 | `search_records` | 同一业务 Domain；稳定源顺序 `id asc`；本地投影 10 列并计算 `pallet_count × unit_quantity`；返回 result_ref 和 51 行摘要 | 155 ms |
| 7 | 5 | `create_view` | `result_ref`；订单日期、订单号、托盘号、产品编码升序 | 41 ms |

首次搜索的源 `order` 采用 `inbound_order_product_id.inbound_order_id.date` 等关系路径。随后成功调用保持相同 Domain、列结构及逻辑 `order_by`，只将源排序改成 `id asc`。因此证据指向首次失败来自源排序参数；Runtime 代码将底层 ORM 异常映射成通用 `invalid_domain_or_order`，没有保留更具体原因。首次调用传回的异常信息未说明是哪一项排序子字段不支持。本次没有改动工具错误映射。

## View 交付与浏览器验证

- Agent 链接：[打开 PVT-06 入库产品明细 List View](http://127.0.0.1:8070/odoo/action-1201)
- `create_view` 返回 Action `1201`、View `3708`、Search View `3709`，模型 `wd.agent.result.row`，本地结果 `51` 行。
- 真实浏览器已打开该链接，标题为 `2 Hoymiles 2026年9月已确认正常入库产品明细`；分页显示 `1–51 / 51`。
- 页面显示 10 个字段：订单日期、入库订单号、客户参考号、托盘号、托盘数量、产品编码、产品名称、单托产品订单数量、计量单位、数量小计。产品编码/名称标题采用简写；用户可判断是否符合期望表述。
- Action 配置排序为订单日期、入库订单号、托盘号、产品编码升序；浏览器日期列显示升序标记。
- [最终答复截图](final-response.png)；[浏览器 List View 截图](list-view-opened.png)。
- 浏览器检查仅确认链接、列结构、排序配置和分页可用；未执行记录集合、字段值或数量小计的业务核验，业务结果由用户判断。

## 调用效率与失败分类

- Runtime 总耗时 49.549 秒中，Responses API 等待合计 47.442 秒（约 95.7%）；七次本地工具共 0.309 秒。主要耗时来自模型请求，不是 ORM 物化或 View 创建。
- Request 2 是一次可避免的失败调用：模型把逻辑列排序传入本地结果的 `order_by`，同时又把多层关联排序路径传给源 `order`；工具返回通用排序/Domain 错误。随后 3 次字段描述没有改变排序能力，增加了一个往返和字段探索；模型再以 `id asc` 稳定分页并让 View 按逻辑列排序，完成交付。
- Business Mapping / Skill 均实际加载且覆盖订单层级、关系和数量公式；没有调用 `discover_models`。但模型仍重复描述映射和 Skill 已明确的父托盘组、订单、产品字段。知识选择本身有效，字段探索存在可省往返。
- 有证据支持的更短候选链路：利用已加载知识直接针对子行做 Local Projection，源排序使用稳定 `id asc`，逻辑排序交给 `order_by`，然后 `create_view`。这是链路分析建议，不是本次额外执行或产品规则。
- 首次工具错误属模型参数/源排序选择与当前工具错误粒度共同造成的调用失败；Agent 自主修正后任务完成。没有证据要求扩展工具、架构或业务规则，本次未对该失败增加产品功能。

## 验收状态

- **工程缺陷修复：PASS。** 修复原因、修改及真实 UI 定向回归均有证据。
- **PVT-06 技术交付：PASS。** Manual 选择、Skill 关联 Mapping Manifest、本地投影、计算列、List View 创建及浏览器打开成功。
- **PVT-06 业务结果：PASS，已关闭。** 用户确认该 List View 业务数据正确；未增加开发侧业务 Oracle。

## 用户业务判定更新（2026-12-09）

用户确认 PVT-06 List View 数据正确，正式判定 PVT-06 PASS 并关闭。此前开发报告中的“等待用户检查”状态据此更新；运行证据与业务数据未被修改。
- IP-CC-04 仍继续逐项执行；不自动进入 PVT-02、PVT-07、PVT-08 或其他 PVT。
