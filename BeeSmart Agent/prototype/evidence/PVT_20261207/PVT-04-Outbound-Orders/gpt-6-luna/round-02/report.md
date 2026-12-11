# PVT-04 第二轮：出库订单查询

日期：2026-12-07（Asia/Shanghai）  
状态：**原生 List View 已交付并在真实浏览器打开；未核对业务记录正确性**  
数据库：`odoo18e_llm`  
模型：`gpt-6-luna`  
Thread：47；用户消息：66；Runtime Run ID：`e3a1911dc46f4192b8dd2746f9cb49c9`

## 本轮输入和 Skill 版本

本轮复用第一轮完全相同的用户任务，未增加技术提示：

> 查询 Hoymiles 客户 2026 年 8 月份已确认的正常出库订单，以订单日期为准，。  
> 显示出库订单号、客户、项目、客户参考号、订单日期、收货公司、送货地址联系人、送货城市、送货国家及订单状态。  
> 按订单日期及订单号升序排列。  
> 返回可直接打开的 List View 链接。

第二轮前确认 Odoo Shell ORM 中 `wd_agent.model_id` 为 `gpt-6-luna`。第一轮用户已完成网页登录；本轮使用已认证的 Odoo 会话，在 Agent UI 新建 Thread 后只提交一次。

本轮读取并使用了用户重写的 [outbound_order/SKILL.md](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/skills/outbound_order/SKILL.md>)，SHA-256：`8497628954bc38c79759bd243c73a459c6d2dec5c6859873ac47a00839ad9b52`。首个 Responses 请求日志确认输入包含联系人、项目、出库订单三套 Mapping 和出库订单 Skill。没有加载入库 Skill，也没有调用 `discover_models`。

Skill 的关键指引是：使用 `billno` 作为订单号和排序字段；按 `date asc, billno asc` 排序；按 `project.owner.name` 判断客户归属；查询范围和字段能由订单根模型表达时直接 `create_view`，不先读取样本或建立本地结果引用。本轮 Agent 的实际工具参数与这些指引一致。

## 执行统计

| 指标 | 第二轮 |
|---|---:|
| 总耗时 | 13.039 秒 |
| Responses 请求 | 2 次 |
| Function Calling | 1 次：`create_view` |
| `discover_models` / `describe_model` / `search_records` | 0 / 0 / 0 次 |
| 输入 Token | 8,260（缓存输入 3,886） |
| 输出 Token | 435 |
| Responses 请求耗时合计 | 11.429 秒 |
| 本地工具执行耗时 | 0.029 秒 |

## 实际执行链路

| 步骤 | 实际动作与结果 |
|---|---|
| 首个 Responses | GPT-6 Luna 收到用户任务、相关 Mapping 和重写后的出库 Skill，直接调用 `create_view`；没有先做字段探索或业务记录样本查询。 |
| `create_view` | 模型：`world.depot.outbound.order`；Domain：`project.owner.name ilike Hoymiles`、`date >= 2026-08-01`、`date < 2026-09-01`、`state = confirm`、`type = outbound`；字段：`billno, owner, project, reference, date, unload_company, delivery_partner_id, delivery_city, delivery_country_id, state`；排序：`date asc, billno asc`。 |
| 工具返回 | 创建 Action 989 / View 3440，链接 `/odoo/action-989`；规范化排序为 `date asc, billno asc, id asc`，附加 ID 仅作为稳定排序键。 |
| 第二个 Responses | Runtime 将 `create_view` 结果送回 GPT-6 Luna，模型直接返回最终答复，没有继续调用工具。 |
| 真实浏览器 | 点击 Agent 的 **Open Odoo List View** 按钮，页面成功打开 `http://127.0.0.1:8091/odoo/action-989`。可见列标题为 BillNo、Owner、Project、Reference、Order Date、Unload Company/Recipient、Delivery Address、Delivery City、Delivery Country、State。没有查看或比对记录值、记录集合。 |

截图见 [`assistant-result.png`](assistant-result.png) 和 [`list-view-opened.png`](list-view-opened.png)。完整用户原文、Skill 哈希及运行前日志偏移也保存在本目录。

## 与第一轮对照

第一轮数据见[上一轮报告](../report.md)。

| 指标 | 第一轮 | 第二轮 | 变化 |
|---|---:|---:|---:|
| Responses 请求 | 21 | 2 | 减少 19 次 |
| Function Calling | 22 | 1 | 减少 21 次 |
| `describe_model` | 7 | 0 | 不再重复探索字段 |
| `search_records` | 9 | 0 | 不再读取样本或本地查询结果 |
| `create_view` | 6 | 1 | 一次创建并完成交付 |
| 工具失败 | 6 | 0 | 消除未存储 `display_name` 排序错误 |
| 总耗时 | 103.837 秒 | 13.039 秒 | 减少约 87.4% |
| 输入 Token | 140,850 | 8,260 | 减少约 94.1% |
| 输出 Token | 4,584 | 435 | 减少约 90.5% |
| 最终按钮与目标 View | 指向两字段的 `action-988` | 指向完整字段的 `action-989` | 本轮一致 |

第一轮的主要偏差是重复字段发现、样本查询、把非存储的 `display_name` 当作排序字段，以及最终按钮指向两字段的试验视图。第二轮使用新的 Skill 内容后，模型直接根据 Skill 提供的模型、关系和真实字段调用 `create_view`；成功链接与可见字段标题符合交付要求，排序参数也使用 `billno`。这些是链路和 View 定义层面的验证；客户范围和记录内容的业务正确性仍由用户判断。

本轮到此结束，不继续 PVT-05，不改代码、Prompt、Mapping、Skill 或 Tool Schema。
