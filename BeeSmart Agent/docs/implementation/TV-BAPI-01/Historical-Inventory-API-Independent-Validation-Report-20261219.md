# 历史库存 Business API 独立业务验证报告

日期：2026-12-19  
环境：本机现有 Docker Odoo，`odoo18e_llm` 开发测试数据库  
范围：库存历史算法的 ORM 自动化验证、Registry 管理员登记/启用及 API 契约核对；不属于 TV01–TV05 的 Agent 任务验收。

## 1. 结论

**算法自动化验证：PASS（5/5 个 Odoo ORM 测试）。** 测试通过独立构造的库存流水和预期值核对历史计算规则。该证据不等于对数据库现存业务库存作了实盘对账，也不代表 Agent 已完成自主调用验收。

**Registry：已创建并启用。** API Code 为 `stock.historical_inventory`，Function 为 `business_api__stock_historical_inventory`，绑定 `stock.move.line._agent_api_historical_inventory`，Provider 为 `stock_barcode_lite`。2026-12-19 在已登录 Administrator 的 Business API Registry 表单点击启用后，界面显示 `enabled=1` 和“Disable”操作，确认已保存为启用状态。

**AI 源码分析：未通过。** 点击 Analyze API with AI 后，请求到配置的 Provider 返回 HTTP 400，服务端日志记录 `BadRequestError`；界面提示源码分析请求失败且 Registry 定义未被改动。没有取得生成草稿、模型 Token 或费用数据。管理员允许手工维护定义，因此本次依据源码手工填写并审核字段，但这不满足 TV-BAPI-01 前置条件中“AI 分析完成”的字面要求；应由用户决定是否在修复 Provider 请求问题并完成 AI 分析后，才进入 Agent 自主选择验证。

因此：库存算法的合成 ORM 验证已通过；Registry 已启用；**TV01–TV05 仍全部 INCOMPLETE，本报告不将其计为通过。** 没有发起真实 Agent Thread/Run 或真实 Responses 任务，也没有调用 Workspace。

## 2. 算法口径与测试证据

实现位于 [`stock_move_line_history_summary.py`](../../../../addons/stock_barcode_lite/models/stock_move_line_history_summary.py)，入口为 `stock.move.line._agent_api_historical_inventory(inventory_category, history_date)`。实现按当前用户时区确定日期次日零点 UTC 截止，精确解析产品分类（完整路径优先；同名多义时报错），仅通过当前用户 ORM 权限查询 `state=done` 的 `stock.move.line`，匹配分类直接所属产品，并将来源、目标库存变化分别记到各自内部货位和托盘维度。拣货类型不参与筛选。数量转换为产品库存单位，按单位精度剔除零余额，保留负余额并生成 warning。

[`test_historical_inventory_api.py`](../../../../addons/stock_barcode_lite/tests/test_historical_inventory_api.py) 中的五项 `TransactionCase` 结果如下：

| 测试 | 核对结果 |
|---|---|
| 入库、内部调拨、换托/拆托及盘点调整 | 源货位托盘 A 余 6；目标货位托盘 B 余 2；目标托盘 C 余 3；批次/托盘维度分别保留 |
| 精确分类、零库存和负库存 | 不包含下级分类产品；零余额行剔除；负余额 `-3` 保留，`is_negative=true` 且 warning 计数为 1 |
| 当前用户时区日终 | `America/Los_Angeles` 的 2026-12-18 截止包含 `2026-12-19 07:30 UTC`，排除 `08:30 UTC` 的后续流水 |
| 库存单位及在途排除 | 2 打（dozen）换算为 24 个库存单位；transit 货位不出现在结果 |
| 分类必须唯一解析 | 不存在或无法唯一确定的分类以验证错误拒绝 |

证据日志：`/private/tmp/historical-inventory-api-test-final.log`。日志记录五项测试均启动，并在 2026-12-19 09:24:35 报告 `0 failed, 0 error(s) of 5 tests`。启动阶段另有六条与本次用例无关的 `column.filter.field.info has no table` Registry 错误；聚焦测试仍全部通过。测试由 Odoo 原生 ORM 测试事务运行；未使用 SQL、未运行真实 LLM。

### 证据边界

- 测试使用测试事务内创建的数据，不查询并核对数据库中的真实库存快照；复杂真实业务记录的对账仍未做。
- 当前实现直接 `search` 当前用户可访问的记录，测试未专门覆盖不同用户 Record Rules、公司范围变化或权限撤销路径。
- 测试覆盖的是历史流水回放算法，不覆盖 Registry JSON Schema 与该实现完整返回值的线上 Dispatch 集成，也不覆盖 Agent 规划行为。
- 退货及换托行为按“来源货位/来源托盘减、目标货位/目标托盘增”的一般流水方向被代表性覆盖；没有声称逐一验证所有生产退货流程或盘点边界情形。

## 3. Registry 登记及启用记录

| 项目 | 实际值 |
|---|---|
| API Code | `stock.historical_inventory` |
| Function Name | `business_api__stock_historical_inventory` |
| Model / Method | `stock.move.line` / `_agent_api_historical_inventory` |
| Provider | `stock_barcode_lite` |
| Registration Status | `Registered` |
| Enabled | 是；Registry 表单复核显示启用勾选且操作变为“Disable” |
| Input | `inventory_category` 与 `history_date`；未增加产品或货位筛选参数 |
| Output | Draft 2020-12 JSON Schema，含日期、时区、分类、完整 rows、行数、负库存数及 warning；行对象含产品、批次/序列号、货位、托盘、数量、单位及负值标记 |

AI Analyze 失败后，管理员按实际已部署源码手工补齐 API Name、Description、Input/Output Schema 和 Usage Instructions 并保存，然后启用。系统的运行时 Descriptor 会把 Description、Usage Instructions 和 Output Schema 放入 Function description，把 Input Schema 作为 Function parameters；因此这些已保存内容将随启用 Function 提供给 Agent。Dispatcher 在每次执行时 fresh-check API 已启用、绑定有效、`agent.use` Capability 和参数 Schema；执行结果在返回前进行 JSON 序列化及 Output Schema 验证。上述结论依据源码调用链，尚未由真实模型调用验证。

## 4. 管理界面缺陷修复

真实 UI 中，选择方法向导原先未在创建瞬态记录时传入 `default_registry_id`，其必填方法字段的候选项上下文不完整，导致 Select Method 无法正常初始化。对 [`business_api_registry_model.py`](../../../wd_agent/models/business_api_registry_model.py) 做了最小修正：在创建向导时传入 Registry 默认上下文，并将首个候选 `_agent_api_*` 方法预选。随后在 UI 选择并保存了 `_agent_api_historical_inventory`。这是 Registry 向导初始化修复，不涉及库存业务计算逻辑。没有为此单独执行 Odoo 自动化测试；验证证据是同一 Docker Odoo UI 中成功选定并保存方法。

## 5. AI Analyze 尝试及限制

源码分析预览显示目标方法、其关联源码摘录及相关 Odoo 字段；披露文字说明仅发送显示的源码和字段定义，不执行方法、不读取业务记录或敏感配置。点击 Analyze 后，Odoo 日志记录 OpenAI Responses 请求 HTTP 400 和 `Business API source analysis failed (BadRequestError)`，向导显示失败提示、没有修改 Registry 定义。没有对 Provider/模型设置做改动，没有重试。错误详情、Responses 用量和费用未从现有日志/界面取得。

## 6. 操作边界与下一步

- 复用 8070 Docker Odoo、`odoo18e_llm`；未新建容器、数据库或测试环境，未使用 SQL，未更改历史库存业务记录。
- API 已启用，但尚未向 Agent 提交自然语言任务。全量 API 结果目前会成为 Function 输出返回给模型上下文；在通用 Dataset 交付能力完成前，不应以大规模历史明细验证 Workspace/二次计算。
- 先由用户决定如何处理 AI Analyze HTTP 400，并确认 TV 的真实 Provider 调用预算；在此前不创建真实 Agent Run。
- 后续小数据量自主 API 选择和 Skill 引导验证需作为两个独立任务，记录各自真实 API 参数、Function 调用及 Provider 用量；不能把本报告中的 ORM 测试视作其替代。

