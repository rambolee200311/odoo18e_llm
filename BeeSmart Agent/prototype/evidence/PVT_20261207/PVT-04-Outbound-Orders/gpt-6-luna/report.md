# PVT-04：出库订单查询执行报告

日期：2026-12-07（Asia/Shanghai）  
状态：**运行完成；链接可打开，但交付字段与排序不完整，PVT-04 部分失败**  
数据库：`odoo18e_llm`  
模型：`gpt-6-luna`  
Thread：46；用户消息：64；Runtime Run ID：`3ed4498a3e9b4c47a651986175bf4c3a`

## 用户任务

本次只提交一次，原文见 [`user_prompt.txt`](user_prompt.txt)：

> 查询 Hoymiles 客户 2026 年 8 月份已确认的正常出库订单，以订单日期为准，。  
> 显示出库订单号、客户、项目、客户参考号、订单日期、收货公司、送货地址联系人、送货城市、送货国家及订单状态。  
> 按订单日期及订单号升序排列。  
> 返回可直接打开的 List View 链接。

## 环境与认证

用户最初反馈登录报错。真实 Odoo 页面显示 `400 Bad Request: Session expired (invalid CSRF token)`。重新打开登录表单后，用户完成认证，浏览器到达 Odoo 首页并进入 BeeSmart Agent。登录失败阶段没有提交 PVT 任务。

使用 Odoo Shell ORM 只读检查了 `wd_agent.model_id`，值为 `gpt-6-luna`；没有更改参数。随后通过 Odoo 内嵌 BeeSmart Agent UI 新建 Thread 并提交用户原文。没有升级模块、修改代码、Prompt、Mapping、Skill、工具定义或数据限制。任务由真实 Odoo Runtime 执行，浏览器随后打开了 Runtime 返回的 View Action。

首个 Responses 请求的输入确实包含联系人、项目、出库订单三套相关 Mapping，以及 `outbound_order/SKILL.md`。没有输入入库 Skill，也没有调用 `discover_models`。由于出库订单查询属于单一模型，运行时未加载不相关 Mapping。

## 执行统计

| 指标 | 结果 |
|---|---:|
| 总耗时 | 103.837 秒 |
| Responses 请求 | 21 次 |
| Function Calling | 22 次：`describe_model` 7、`search_records` 9、`create_view` 6 |
| Function Calling 成功 / 失败 | 16 / 6 |
| `discover_models` | 0 次 |
| 输入 Token | 140,850（其中缓存输入 130,708） |
| 输出 Token | 4,584 |
| 输入与输出合计 | 145,434（按各次 Responses usage 累加） |
| Responses 请求耗时合计 | 101.269 秒 |
| 本地工具执行耗时合计 | 0.295 秒 |

输入 Token 按每次 Responses 请求统计，会重复计入后续请求携带的会话上下文；缓存输入是输入 Token 的子集，不应再次加到总输入上。未查询模型收费价格，因此不报告费用。

## 逐次 Responses 与工具链路

“继续请求”依据运行时可观察的调用链解释：模型在一个 Responses 返回 Function Call 后，Runtime 执行工具并把工具结果送入下一个 Responses；只有最后一次不再返回 Function Call，Runtime 才结束。下表不推断或复述不可读取的模型内部推理，只记录实际请求序号、工具参数与可见返回。

| Responses | Function Calling 与实际动作 | 后续可见结果 |
|---:|---|---|
| 1 | `describe_model`：出库订单模型，首批订单号、日期、状态及送货字段候选 | 返回 8 个可用字段；没有确认客户参考号等候选字段 |
| 2 | `describe_model`：同一模型，改查 `reference`、`customer_ref` 等候选 | 返回 `reference`、`project`、`unload_company`、`delivery_partner_id` |
| 3 | `describe_model`：同一模型，再查订单号及国家字段候选 | 找到 `display_name`、`delivery_country_id` 等字段 |
| 4 | 并行 3 次 `describe_model`：查询 `project.project`、`res.partner`、出库订单字段 | 3 次均成功；补充了项目及联系人模型元数据 |
| 5 | `describe_model`：再次查询出库单的 `owner`、`project` | 两字段可用 |
| 6 | `create_view`：按客户、日期、类型、状态过滤，按 `date, display_name` 排序 | 失败：`display_name` 未存储，不能用于 SQL 排序 |
| 7 | `search_records`：本地模式重复相同 Domain 和无效排序 | 同一未存储字段错误 |
| 8 | `search_records`：移除客户条件但保留无效排序 | 同一未存储字段错误 |
| 9 | `search_records`：出库订单空 Domain，`limit=2` 样本查询 | 返回 2 条样本，工具报告匹配数 3,227 |
| 10 | `search_records`：仅加 2026-08 日期范围，`limit=2` | 返回 2 条样本，工具报告匹配数 316 |
| 11 | `search_records`：加出库类型及确认状态，仍使用无效排序 | 同一未存储字段错误 |
| 12 | `search_records`：日期及出库类型，`limit=2` | 返回 2 条样本，工具报告匹配数 316 |
| 13 | `search_records`：日期、出库类型及确认状态，`limit=2` | 返回 2 条样本，工具报告匹配数 255 |
| 14 | `search_records`：本地模式查询日期、类型及状态，不带客户条件 | 返回本地 `result_ref`，业务记录未随结果回传模型 |
| 15 | `create_view`：基于上述本地结果创建 `action-986`，字段为订单显示名、日期、类型、状态 | 成功，但 Domain 没有 Hoymiles 客户条件，字段也不完整；此 View 后续未作为最终交付链接 |
| 16 | `search_records`：加入 `owner.name ilike Hoymiles`，`limit=2` | 返回 2 条样本，工具报告匹配数 127 |
| 17 | `create_view`：使用 Hoymiles、日期、类型、状态 Domain，字段包括显示名、客户、项目、参考号、日期及收货信息 | 成功创建 `action-987`；有效排序为 `date asc, id asc`，没有实现订单号第二排序 |
| 18 | `create_view`：再次要求 `date, display_name` 排序 | 失败：`display_name` 未存储 |
| 19 | `create_view`：名称为 `Test`，将字段缩减为显示名、日期，按日期及 ID 排序 | 成功创建 `action-988` |
| 20 | `create_view`：尝试直接按 `display_name` 排序 | 失败：`display_name` 未存储 |
| 21 | 无 Function Call | Runtime 完成，Agent 返回最终答复 |

五次成功的样本模式查询各向模型返回最多 2 条记录（共 10 条样本返回，记录可能重复）；另有一次本地结果查询没有向模型返回完整数据集或 ID 列表。其余 `search_records` 本地结果模式失败或只返回本地引用。此处不核验样本或 View 中业务记录的正确性。

## 最终交付及浏览器结果

Agent 最终文本称按项目 Owner 筛选 Hoymiles，并声明匹配 127 条；同时说明只能按订单日期升序、无法保证同日按订单号升序。该数量及业务范围未作独立 Oracle 核对。

交付链接存在不一致：最终文本里的 `/odoo/action-987` 是普通 Markdown 字符串，没有成为页面中的可点击锚点；真正显示的 **Open Odoo List View** 按钮指向 `/odoo/action-988`。我通过真实浏览器打开了这个按钮链接，Odoo 页面成功加载，页面标题为 `[BeeSmart Agent Action] 2 Test`，实际 List View 只有 `Display Name`、`Order Date` 两列。截图见 [`list-view-opened.png`](list-view-opened.png)，Agent 答复截图见 [`assistant-result.png`](assistant-result.png)。

因此，访问链接技术上可打开，但最终可点击的 View 是试验性两字段视图，没有满足用户要求的字段集合。`action-987` 的工具返回字段覆盖了大部分请求字段，但没有订单号升序，并且它不是最终按钮链接。未检查记录值或记录集合。

## 结果分析

- Mapping 和出库 Skill 已加载，且 Agent 直接使用 `world.depot.outbound.order`，未调用模型发现工具。
- 字段探索重复：同一出库模型连续 `describe_model` 多次，后续又重复查询；首次字段请求中还包含多个不匹配的候选字段。
- `display_name` 被正确识别为显示用订单号，但它是非存储字段。Agent 多次把它用作 SQL 排序字段，导致 3 次工具错误；工具反馈后，Agent仍继续多轮搜索与 View 创建。
- 客户归属过滤直到第 16 次 Responses 才出现；此前已进行未带客户条件的样本查询及创建 `action-986`。
- 成功创建包含较多请求字段的 `action-987` 后，Agent又创建 `action-988`（名称为 `Test`、只有两列），并将它设为最终可点击按钮目标。最终文本仍引用 action-987，造成文本链接与实际按钮不一致。
- 多次 Function Calling 后每次都需要新的 Responses 请求。21 次响应中只有最后一次直接形成最终答复；工具调用和结果本身耗时很少，主要耗时来自模型请求往返和重复上下文。

本次验证到此结束。没有重试用户任务、切换模型或进行业务数据正确性核查。

## 证据文件

- [`environment-check.json`](environment-check.json)
- [`user_prompt.txt`](user_prompt.txt)
- [`log-start-offset.txt`](log-start-offset.txt)：`debug_logs/odoo_181.log` 的本次运行起始偏移
- [`browser-login-required.png`](browser-login-required.png)：登录表单
- [`fresh-login-after-csrf.png`](fresh-login-after-csrf.png)：CSRF 错误后重新打开的登录页
- [`running.png`](running.png)：运行中界面
- [`assistant-result.png`](assistant-result.png)：Agent 最终答复和链接
- [`list-view-opened.png`](list-view-opened.png)：浏览器实际打开的 List View
