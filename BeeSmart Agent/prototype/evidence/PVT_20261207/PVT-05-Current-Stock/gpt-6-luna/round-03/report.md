# PVT-05：当前库存查询（第三轮）

日期：2026-12-07（Asia/Shanghai）  
结果：**Odoo 服务重启后，Stock Skill 已实际进入模型上下文；Project Mapping/Skill 仍未被相关性规则选中。Agent 返回可打开的原生 List View，工具报告 0 条记录。未独立核对业务数据。**  
数据库：`odoo18e_llm`  
模型：`gpt-6-luna`  
Thread：50；用户消息：72；Runtime Run ID：`9e88ba1cebee4366b39187ecd62ce36d`

## 服务重启

重启前 PID 35231 占用 Odoo HTTP 端口 8091。已向该进程发送 SIGTERM，确认端口释放，再使用原工作目录和 `venv/bin/python odoo-bin -c odoo.conf` 启动服务。新进程 PID 40621 在 8091 监听；使用原 `odoo.conf`，数据库仍为 `odoo18e_llm`。没有执行模块升级，没有创建数据库。`workers = 0`。

新服务加载的模块路径由 `odoo.conf` 的 `addons_path` 指向本工作区 `BeeSmart Agent`，Runtime 源码为 `wd_agent/models/agent_runtime.py`，Skill 目录为 `wd_agent/skills`。第三轮诊断日志由新进程处理，且首个 Responses 输入实际包含当前 Stock Skill 内容，证明本次进程已加载更新后的 Runtime 源码。

## 用户任务与执行边界

在新 Thread 中通过真实 Odoo Agent UI 只提交一次，与前两轮完全相同：

> 查询 Sunrise 产品当前仓库内数量大于 0 的实际库存。  
> 显示仓库、库位、托盘号、产品编码、产品名称、批次号、保质期、库存数量及计量单位。  
> 按仓库、库位、托盘号及产品编码升序排列。  
> 返回可直接打开的 List View 链接。

运行时模型为 `gpt-6-luna`。没有更改模型参数、Mapping、Skill、Prompt、Runtime 或工具定义；没有追加提示、人工干预或第二次提交。

只通过 Runtime 日志记录 Agent 工具输出，并在真实浏览器查看最终视图链接、标题、列标题和 Action 排序定义。没有读取或核对库存行值。

## 实际加载的 Mapping 与 Skill

首个 Responses 请求输入为 16,566 字符，包含两个 Mapping 区段：`product.md` 与 `stock.md`；与当前文件全文匹配。请求包含 **Stock Skill** 区段，内容与当前 `stock/SKILL.md` 全文匹配。

没有选择 `project.md`，也没有加载 `project/SKILL.md`。Stock Mapping 中出现 `project.project` 等关系描述，不代表 Project Mapping 已加载。原始任务没有“项目”“客户”“货主”等 Project/Contact 选择词，页面上下文也没有项目活动模型；当前 Runtime 仅在匹配到 Project Mapping 后才附带 Project Skill。因此服务重启解决了 Stock Skill 的进程版本问题，但不会改变 Project Mapping/Skill 的相关性选择结果。

## 执行统计

| 指标 | 第三轮 | 第二轮 | 第一轮 |
|---|---:|---:|---:|
| 总耗时 | 56.384 秒 | 93.325 秒 | 74.323 秒 |
| Responses 请求 | 9 | 15 | 13 |
| Function Calling | 10 | 19 | 18 |
| 工具失败 | 0 | 3 | 1 |
| 输入 Token | 94,953 | 106,175 | 63,562 |
| 缓存输入 Token（包含于输入中） | 82,712 | 94,294 | 55,527 |
| 输出 Token | 3,072 | 4,281 | 4,706 |
| 输入 + 输出 Token | 98,025 | 110,456 | 68,268 |
| Responses 耗时合计 | 53.506 秒 | 90.129 秒 | 71.810 秒 |
| 本地工具耗时合计 | 0.111 秒 | 0.332 秒 | 0.651 秒 |

第三轮工具调用：`describe_model` 4 次、`search_records` 4 次、`discover_models` 1 次、`create_view` 1 次。没有工具失败。

### 每次 Responses 请求

Token 顺序为输入 / 缓存输入 / 输出；缓存输入是输入 Token 的子集。

| 请求 | Token（输入 / 缓存 / 输出） | API 耗时 | 后续动作 |
|---:|---:|---:|---|
| 1 | 8,231 / 0 / 342 | 6.430 秒 | 并行描述 `stock.quant`、`product.template`、`product.product` 的字段。 |
| 2 | 9,090 / 8,228 / 1,238 | 11.635 秒 | 本地 `stock.quant` 查询；结果引用报告 0 条。 |
| 3 | 10,383 / 9,087 / 110 | 3.852 秒 | 搜索产品模板名称包含 Sunrise；0 条。 |
| 4 | 10,541 / 10,380 / 78 | 3.743 秒 | 搜索产品变体名称包含 Sunrise；0 条。 |
| 5 | 10,667 / 10,538 / 110 | 5.212 秒 | 搜索产品内部编码包含 Sunrise；0 条。 |
| 6 | 10,825 / 10,664 / 395 | 6.384 秒 | 搜索 Sunrise 对应的 BeeSmart 项目档案/客户账户模型；0 个候选。 |
| 7 | 11,249 / 10,822 / 359 | 5.579 秒 | 再描述 `stock.quant` 中与产品、批次和保质期有关的字段。 |
| 8 | 11,750 / 11,246 / 351 | 6.158 秒 | 创建 List View Action 993，工具成功，报告结果数为 0。 |
| 9 | 12,217 / 11,747 / 89 | 4.513 秒 | 无工具调用，Agent 返回 Action 993 链接并说明没有查到匹配记录。 |

### Function Calling 明细

| Call | Responses | 调用及结果 |
|---:|---:|---|
| 1 | 1 | `describe_model(stock.quant)`：查询产品、模板、单位、库位、仓库、批次、包装、数量字段；成功。 |
| 2 | 1 | `describe_model(product.template)`：查询名称和变体关系；成功。 |
| 3 | 1 | `describe_model(product.product)`：查询内部编码、名称和模板关系；成功。 |
| 4 | 2 | 本地 `search_records(stock.quant)`：模板名称 ilike Sunrise、数量大于 0、内部库位；返回 `result_ref`，工具报告 source/result count 均为 0。 |
| 5 | 3 | `search_records(product.template)`：名称 ilike Sunrise；0 条。 |
| 6 | 4 | `search_records(product.product)`：名称 ilike Sunrise；0 条。 |
| 7 | 5 | `search_records(product.product)`：内部编码 ilike Sunrise；0 条。 |
| 8 | 6 | `discover_models`：搜索 BeeSmart 项目档案/客户账户 Sunrise；0 个候选模型。 |
| 9 | 7 | `describe_model(stock.quant)`：检查保质期、产品编码/名称、批次等候选字段；返回可读的直接关联字段和 `expiration_date`。 |
| 10 | 8 | `create_view`：使用 8 个 Quant 直接字段创建 Action 993；成功。 |

## 最终 List View 检查

Agent 返回 [`http://127.0.0.1:8091/odoo/action-993`](http://127.0.0.1:8091/odoo/action-993)。点击最终答复中的 **Open Odoo List View** 后，真实浏览器正常打开；页面标题为 **[BeeSmart Agent Action] 2 Sunrise 当前正库存**。

列标题为：`Warehouse`、`Location`、`Package`、`Product`、`Lot/Serial Number`、`Expiration Date`、`Quantity`、`Unit of Measure`。

Action 排序为：`warehouse_id asc, location_id asc, package_id asc, product_id asc, id asc`。仍按产品关联字段排序，没有按产品编码排序；产品编码和名称也没有拆分为两列。View Generator 创建成功，工具报告 0 条记录。没有独立核对筛选结果是否符合业务要求。

Agent 最终回复称产品模板名称未找到 Sunrise，且本地正库存结果为空。这里的 0 是工具/Agent 输出，不是独立 Oracle 验证。

## 与前两轮对照及链路分析

### 执行变化

- 第一轮和第二轮加载 Product、Stock Mapping，但没有 Skill 内容。两轮先把 Sunrise 解释为产品分类，以 `categ_id child_of 22` 查询，随后都报告 674 条库存；两轮都未做业务记录正确性核对。
- 第三轮在重启后的进程中实际加载 Stock Skill。Agent 直接从 `stock.quant` 的产品模板名称开始本地查询，随后分别检查模板名称、变体名称、内部编码，并探索项目档案/客户账户模型。它没有使用第一、二轮的产品分类 ID 22 回退路径，也没有把通用产品列表样本传入模型。
- 第三轮比第二轮少 6 次 Responses、9 次 Function Calling、36.941 秒和 12,431 个输入/输出合计 Token；工具失败从 3 次降为 0。比第一轮少 4 次 Responses、8 次 Function Calling、17.939 秒，但总 Token 多 29,757。
- 第三轮首请求输入 Token 为 8,231，高于前两轮的 1,710；这与实际注入 23 KB Stock Skill 相符。总 Token 仍低于第二轮，因为第三轮减少了多轮请求和宽泛的产品样本查询。

### 问题归类

- **Skill 加载：** 重启使当前 Python 注册表在运行进程中生效；Stock Skill 确认加载。Project Skill 未加载是当前映射相关性选择所致，与重启无关。
- **业务语义：** Agent 没有假定 Sunrise 是产品类别，而是把它当作产品模板名称筛选；最后报告 0 条。该业务解释是否正确仍由用户判断。
- **工具能力：** 直接字段可用于创建 View；产品编码和名称仍合并在 `product_id` 关联列，产品编码排序仍未实现。本轮一次性成功创建 View，没有新增工具错误。
- **模型执行：** 模型没有重复探索同一产品全量目录；但仍分别搜索模板名、变体名、内部编码，并调用一次模型发现。它只创建一个 View，链路短于前两轮。

本轮到此结束。不自动修复、不重复任务、不进入 PVT-06。

## 证据

- [第一轮报告](../report.md)
- [第二轮报告](../round-02/report.md)
- [提交前页面](before-send.png)
- [Agent 最终答复](final-response.png)
- [Action 993 List View](list-view-opened.png)
- [结构化统计](execution-summary.json)
