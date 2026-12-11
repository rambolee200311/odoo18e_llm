# PVT-02 Auto + Manual：AWS 续行验证报告

日期：2026-12-09（Asia/Shanghai）  
状态：**技术执行中断 / 用户任务 INCOMPLETE**  
业务结果：**未验收**（无可打开的 List View，未进行独立数据核对）

## 结果摘要

已将 Inbound Order Skill v2 发布到 AWS Odoo Knowledge Catalog，重启 8091，并修复测试库与当前 worlddepot ORM Registry 之间的单列 Schema 漂移。实际向 GPT-6 Luna 提交一次 PVT-02 用户任务。Manifest 证明本 Run 实际加载了 Inbound Skill v2、Outbound Skill v1、Stock Skill v1，以及 Contact、Inbound、Outbound、Product、Stock 五套 Mapping。

Agent 首轮调用了入库、出库和正数库存查询；之后因两次 create_view 参数与所选 Recordset 调用模式不匹配、两次 execute_local_script 引用了不兼容的旧式 result_ref 而继续尝试。Agent 后续改为 Local Data Workspace 投影，成功保存入库及出库投影，但对 251,760 条正库存源行的完整投影运行约 59.6 秒后失败，错误为 InterfaceError，且未保留部分结果。Odoo 同时记录了 server reload；第 14 次 Responses 只有请求开始记录，没有完成事件，最终 UI 没有 Agent 回复或 List View。

本 Run 观察耗时约 164.942 秒至最后一条 Runtime 事件；其中 Odoo server reload 发生在开始后约 163.847 秒。13 次 Responses 完成，另有第 14 次已开始但没有完成记录；共 15 次 Function Calling，9 次成功、6 次失败。已完成 Responses 累计输入 327,896 Tokens、输出 5,440 Tokens、缓存输入 299,105 Tokens。没有可用的美元费用记录，不估算费用。

本次没有提交第二次任务，没有进行业务结果正确性核对。PVT-02 保持未完成状态，不据此判断业务数据正确与否。

## 任务和运行标识

- 提交方式：真实 Odoo Agent UI；模型：GPT-6 Luna；知识模式：Auto + Manual。
- 用户手工选择：Inbound Order Skill、Outbound Order Skill；未手工选择 Mapping、Package、Project 或 Stock Skill。
- 用户任务原文保存在 [user-prompt.txt](user-prompt.txt)。
- Runtime Run：5785bb7db82b402d8e9311298f33b2d6。
- 后端 Thread ID：23391；Message ID：224。前一 Run-02 也记录 Thread ID 23391、Message ID 223；因此这是同一后端 Thread 的续行，不作为独立新 Thread 样本。
- 运行时版本：wd_agent 18.0.1.0.16；测试数据库：odoo18e_llm。
- 本 Run 没有 task_completed 或 task_terminated 日志事件。最后事件是第 14 次 Responses 请求开始。8091 进程在同一时间段触发 server reload 并退出，最终 UI 截图显示空的 New Agent Thread 页面、任务文本仍在输入框中，没有 Assistant 回复。

## 提交任务

本次保留 Run-02 原任务，只按用户澄清改写客户条件为“客户名称包含 Hoymiles”：

> 查询客户名称包含 Hoymiles 的客户未取消的正常出入库订单中出现过，或者当前存在正数库存的所有有效产品。  
> 产品不得重复。  
> 显示产品编码、产品名称、产品类别、计量单位、条形码、重量、体积及 HS Code，按产品编码升序排列。  
> 返回可直接打开的 List View 链接。

## 知识选择及 Manifest

Manifest 写入成功，状态为 complete。Manifest SHA-256 为 ad2987559cff5521a9867995ba814481e9d06c9d6bca574f15809f5850624c90；Knowledge Block SHA-256 为 09554be51a0ef21254d68c091973b2d7a23f644a78f27924b3124386d1b68f2b。

- 自动选择 Mapping：Contact、Inbound Order、Outbound Order、Product、Stock。
- 手工选择 Skill：Inbound Order v2、Outbound Order v1。
- 自动选择 Skill：Stock v1。
- Inbound Order v2 正文 SHA-256：3dc55498f0782f9f780c530c33189f4143048f1797cd5614cbb2ba2b18d21677；与本地 Skill 文件一致。
- Manifest 表明 Inbound Skill v2 通过当前 Run 实际注入；正文已删除托盘组上的 product_serial_number_ids 关系行及“产品序列号”整节，保留 is_serial_tracked。Skill 变更没有改变 Runtime 的工具执行行为。

完整文档版本、正文哈希、选择来源及关联理由见 [manifest.json](manifest.json)。

## Responses 请求统计

逐次完整请求输入、模型输出、工具定义、Usage、错误和时间记录见 [runtime-trace.json](runtime-trace.json)。第 14 次请求仅有 started 事件，没有 response completed 事件，因此不计入 Usage 总数。

| 指标 | 本 Run |
|---|---:|
| Responses 请求开始 | 14 |
| Responses 完成 | 13 |
| 已完成请求输入 Tokens | 327,896 |
| 已完成请求输出 Tokens | 5,440 |
| 缓存输入 Tokens | 299,105 |
| 非缓存输入 Tokens | 28,791 |
| 已完成 Responses 请求耗时累计 | 75.499 秒 |
| Function Calling | 15 |
| 成功 / 失败 | 9 / 6 |
| 工具执行耗时累计 | 87.009 秒 |
| 观测到最后 Runtime 事件 | 164.942 秒 |
| 最终 List View 链接 | 无 |

## 逐次调用链路

| FC | 请求 | 工具及实际行为 | 返回结果 / 失败原因 | 耗时 |
|---:|---:|---|---|---:|
| 1 | 1 | 入库托盘产品；项目 Owner 名称 ilike Hoymiles、未取消、入库、有效产品，投影到 product_id | 839 条源记录，127 个产品 | 68 ms |
| 2 | 1 | 出库产品；项目 Owner 名称 ilike Hoymiles、未取消、出库、有效产品，投影到 product_id | 2,951 条源记录，116 个产品 | 95 ms |
| 3 | 1 | stock.quant；quantity > 0、有效产品，投影到 product_id | 251,760 条源库存记录，1,252 个产品；完整数据留在 Odoo 本地 | 12.747 s |
| 4 | 2 | create_view，合并上述三个 Recordset 引用，并传 order_by | ValidationError：order_by 只支持单一 result_ref 视图 | 0 ms |
| 5 | 3 | 再次 create_view，继续使用 Recordset 合并模式，但缺少 model、domain、order 等必需参数 | ValidationError：Recordset View 参数不完整 | 0 ms |
| 6 | 4 | describe_model 查询产品字段 | 成功返回 product.product 字段元数据 | 14 ms |
| 7 | 5 | execute_local_script，尝试将三个旧式 result_field 引用作为持久临时数据集 | SafeToolExecutionError：result reference 不可用；该 Function 只能读取当前 Run 的 Local Data Workspace 结果 | 129 ms |
| 8 | 6 | create_view，把旧式 Recordset 引用当作 result_ref | SafeToolExecutionError：result reference 不可用 | 1 ms |
| 9 | 7 | 重复入库订单产品查询 | 再次返回 839 条源记录、127 个产品 | 24 ms |
| 10 | 8 | 重复出库订单产品查询 | 再次返回 2,951 条源记录、116 个产品 | 57 ms |
| 11 | 9 | 重复正库存查询 | 再次返回 251,760 条源记录、1,252 个产品 | 12.418 s |
| 12 | 10 | 再次用 execute_local_script 合并旧式 Recordset 引用 | SafeToolExecutionError：result reference 不可用 | 115 ms |
| 13 | 11 | 改用 Local Data Workspace columns 投影入库托盘产品明细 | 成功物化 839 行，2 个批次 | 430 ms |
| 14 | 12 | 用 columns 投影出库产品明细 | 成功物化 2,951 行，6 个批次 | 1.336 s |
| 15 | 13 | 用 columns 投影 251,760 条正库存源行及产品字段 | 59.575 秒后 SafeToolExecutionError / InterfaceError；工具报告完整结果无法物化，未保留部分结果 | 59.575 s |

请求 14 于 15:00:00.700（Asia/Shanghai）记录为 started，之后没有完成输出或最终消息。Odoo 在 14:59:59.605 记录 “Initiating server reload”，随后 8091 进程退出。实际失败与约 60 秒的本地物化耗时高度接近；现有证据不能确认具体 watchdog 配置值，因此报告不将其断言为确定的配置根因。

## 工具数据路径和结果

- 首轮使用 legacy result_field 路径，工具只返回 result_ref、模型、源记录数及去重产品数；没有把业务记录或完整 ID 清单传给模型。
- Agent 用这些 Recordset 引用尝试调用 create_view 和 execute_local_script，但把两类不同的引用模式混用，收到明确错误后重复尝试。
- 后续成功建立了入库 839 行、出库 2,951 行的 Local Data Workspace 投影。第三份库存投影未完成。
- 没有一次 create_view 成功，没有 List View Action 或可访问链接。
- 本次没有成功运行 Python Worker；两次 execute_local_script 在解析结果引用阶段失败，脚本没有进入可用的数据加工链路。
- 业务工具结果只作为模型执行反馈，不是独立 Oracle，不代表业务范围已验收。

## 与 Run-02 对照

| 指标 / 结果 | Run-02 | 本 Run |
|---|---:|---:|
| Responses 开始 / 完成 | 7 / 7 | 14 / 13 |
| Function Calling | 13 | 15 |
| 观测耗时 | 55.301 秒 | 至最后事件 164.942 秒，之后被中断 |
| 输入 Tokens | 165,142 | 327,896（只计 13 个完成响应） |
| 输出 Tokens | 2,606 | 5,440（只计 13 个完成响应） |
| 缓存输入 Tokens | 140,142 | 299,105 |
| List View | 无 | 无 |
| 主要失败 | Registry 声明 serial_number 但表缺列，后续事务级联失败 | 错用 Recordset/Local Result 引用路径；库存完整投影约 59.6 秒后失败，随后 Odoo reload |

Run-02 的缺列异常本次未再出现，Schema 同步有效；但该修复没有消除 Agent 的工具路径选择错误和大数据本地物化失败。PVT-02 仍未交付用户要求的 List View。

## 调用效率与问题分类

- **必要调用：** 首次并行查询入库、出库和正数库存，是任务的数据来源。
- **重复调用：** 请求 7–9 重复首轮入库、出库、库存搜索；相同源记录数再次被读取。
- **无效调用：** 两次错误参数的 create_view、两次对 legacy Recordset ref 调用 execute_local_script、一次把 Recordset ref 传给 result_ref 的 create_view 均未产生可复用结果。
- **继续请求原因：** 模型在 create_view/脚本路径错误后尝试改用 describe_model 及新的数据投影，后续又重复搜索，并继续寻找可建 View 的结果集。
- **知识加载效果：** Manifest 确认 Inbound Skill v2、Outbound Skill、Stock Skill 和关联 Mapping 均已加载。模型起始的两条业务 Domain 符合用户澄清的包含语义，但知识注入并未避免旧 Recordset 与 Local Result 引用混用。
- **工程 / 环境问题：** 正库存投影完整物化失败，Odoo 同时 reload；运行过程没有 task_terminated 诊断事件。这是可复现的技术容量/请求终止问题，尚未确定精确配置根因。
- **模型工具使用问题：** create_view 参数组合不符合调用分支；execute_local_script 收到不支持的旧式 Recordset 引用；这些是本 Run 的模型调用错误，不据此自动修改 Prompt、Skill 或工具契约。
- **业务结果：** 没有 List View，因此用户未能判断记录集合、字段或排序；不执行额外数据核对。

## Schema 修复和环境副作用

为解除 Run-02 已复现的错误，检查发现当前 worlddepot 源码在入库托盘明细模型上声明存储字段 serial_number，而表中缺少该列。停止 8091 后，使用 Odoo 模块升级机制运行：

env PYTHONPATH=/home/ubuntu/beesmart-cc03/python-lib /www/wwwroot/odoo18ce/venv/bin/python /www/wwwroot/odoo18ce/odoo/odoo-bin -c /home/ubuntu/beesmart-cc03/odoo.conf -d odoo18e_llm -u worlddepot --stop-after-init --logfile=/home/ubuntu/beesmart-cc03/worlddepot-upgrade.log

验证显示 Registry 和数据库列都存在 serial_number，worlddepot 模块升级完成。但模块升级日志同时记录删除了两项模块元数据：

- ir.model.access：worlddepot.access_world_depot_outbound_order_pack_product_stock_manager。
- ir.model.fields：worlddepot.field_stock_package_destination__pallet_name。

升级期间还出现 9 条 “Model column.filter.field.info has no table” 错误日志，尽管随后记录 Modules loaded 和 Registry loaded in 65.975s。未检查被删除字段的历史值，也未尝试恢复；这些字段/权限清理是本次 Schema 升级的副作用，需在项目环境记录中保留。

第一次重启 8091 时命令缺少 PYTHONPATH，导致 onlyoffice_odoo 导入 jwt 失败、登录返回 HTTP 500。随后用正确的 PYTHONPATH 重启成功，/web/login 返回 HTTP 200。PVT 中本地物化失败触发 server reload 后，再次恢复服务；当前 8091 登录页返回 HTTP 200，8091 进程运行。8069 实例未停止。

## 最终状态

- 新 Inbound Skill v2：已发布并被本次 Run 实际加载。
- 8091：运行正常，登录页 HTTP 200。
- PVT-02：**未完成 / INCOMPLETE**。
- List View 链接：无。
- 业务数据：未独立核对，留待用户判断。
- 本次没有代码、Prompt、Mapping、Tool Schema 修改；没有进行自动重试。
- 当前停止 PVT-02，不自动再次提交任务。Run 的完整事务外诊断事件、Manifest、Before/After UI 截图及机器汇总见本目录文件。

