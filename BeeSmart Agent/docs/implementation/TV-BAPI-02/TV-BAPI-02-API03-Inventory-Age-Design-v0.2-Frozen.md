# TV-BAPI-02 API03 产品库存库龄设计 v0.2 Frozen

**状态：Frozen，批准进入开发**　**日期：2026-12-20**

## 1. 目的与边界

`stock.inventory_age` 按一个直接存货分类及历史日期，重放已完成库存移动，返回日终仍在库的模拟 FIFO 年龄层。API 仅提供标准业务事实；库龄区间、占比、超期筛选和报表留给 Local Data Workspace。入参仅为 `inventory_category`、`history_date`。不写库存记录、不建立年龄台账、不调用估值层，也不声称年龄层等于实物追踪。

API01 `stock.historical_inventory` 的合同与口径不变。对每个 API01 库存单元，API03 已知年龄层数量与未知年龄层数量合计必须等于 API01 正库存；API01 负库存单独报告异常。

## 2. 源码调查与可复用事实

- [`stock_move_line_history_summary.py`](../../../../addons/stock_barcode_lite/models/stock_move_line_history_summary.py) 提供当前用户时区、日终 UTC 截止、精确分类、公司可见内部货位、done move line、`date,id` 顺序及 API01 来源/目标货位和托盘回放。API03 在同样范围外额外把内部/在途位置作为年龄层回放节点；在途余额不输出。
- [`stock_move_line_inventory_apis.py`](../../../../addons/stock_barcode_lite/models/stock_move_line_inventory_apis.py) 实现模拟年龄层。产品数量换算到产品库存单位；年龄层仅在本次调用内存中存在。
- 现有 SUNRISE lifecycle/package 报表记录产品、批次或托盘生命周期起点，无法表达同一个 API01 库存单元中多次入库的剩余数量分层，因此不复用其结果作为 API03 库龄。
- 现有退货代码可沿来源 move 找退货关系，但不保存历史出库的 FIFO 年龄层分配；API03 按本冻结规则重新重放，不把该关系伪装成精确实物年龄。
- `stock.valuation.layer.remaining_qty` 属于估值成本机制，没有本 API 需要的完整货位和托盘粒度，也不是这里的通用业务事实来源。

## 3. 冻结业务规则

1. 分类精确匹配，仅该分类直接所属产品；日期按当前用户时区解释为日终，所有移动业务日期统一取 `stock.move.line.date` 转换至当前用户时区后的日期。
2. 入库日计为第 1 天；库龄 `history_date - inbound_date + 1`。输出原始入库日期、剩余量和天数，不在 API 内分组。
3. 已完成库存移动按 `date,id` 顺序回放。来源货位扣减并使用 `package_id`；目标货位增加并使用 `result_package_id`。各库存单元按产品、批次/序列号、货位、托盘和产品库存单位独立追踪。
4. 来源与目标都是内部/在途追踪位置时，年龄层随数量搬移；内部移位、拆托、换托及经过在途货位不重置原入库日期。只向调用者返回其当前可读范围内的内部货位，不输出在途余额。
5. 外部来源进入库存视为入库并按该 move line 本地日期建立已知年龄层。客户退货视为新的入库，按退货 move line 日期重新起算。正向盘点调整及无法追溯来源的正数量记为未知库龄，不猜日期。
6. 出库和减少按年龄层 FIFO 扣减。负库存作为独立异常；后续入库优先抵销负余额，超出部分才建立新的年龄层。API01 的负库存不生成负库龄行。
7. 数量换算到产品库存单位，按产品 UoM 精度剔除零行；保留负库存异常。已知与未知年龄层汇总必须与 API01 同库存单元正余额一致。
8. Business Skill 的展示分组口径为 1–30、31–90、91–180、181 天及以上；API 不预设或返回年龄段。

### 未知年龄层参与后续减少的处理约定

源码实现把未知层作为独立池，并在无法判断其 FIFO 位置时优先扣除未知层，避免把不确定数量错误标为已知年龄。这是实现中的保守分配约定，不是可由库存流水证明的物理事实。真实 SUNRISE 样本未出现未知年龄层，因此实际记录不能验证该优先顺序；如业务要求未知层与已知层采取其他减少分配次序，应在后续业务评审明确后再调整。

## 4. API 契约和 Dataset 粒度

入参：

| 参数 | 类型 | 说明 |
|---|---|---|
| `inventory_category` | string | 精确分类路径或唯一名称，不包含下级分类。 |
| `history_date` | date | 当前用户时区下的库存日终日期。 |

输出顶层元数据包含 `as_of_date`、`timezone`、分类、`rows`、行数、未知库龄行数、负库存数量及 warnings。`rows` 每行字段为：

| 字段 | 类型 | 含义 |
|---|---|---|
| `product_id`, `product_code`, `product_name` | integer/string | 产品身份和展示名 |
| `lot_id`, `lot_name` | nullable integer/string | 批次/序列号 |
| `location_id`, `location_path` | integer/string | 日终内部货位 |
| `package_id`, `package_name` | nullable integer/string | 日终托盘 |
| `inbound_date` | nullable date | 已知年龄层起始日；未知时为空 |
| `quantity` | positive number | 年龄层剩余量 |
| `uom_id`, `uom_name` | integer/string | 产品库存单位 |
| `age_days` | nullable integer | 已知库龄天数；未知时为空 |
| `age_status` | `known` / `unknown` | 库龄是否可从本次历史回放确定 |
| `anomaly_code` | nullable string | 未知来源/年龄层不足等异常标记 |

每个年龄层独立成为 Dataset 行；相同库存键、不同 `inbound_date` 不合并。启用的 Registry 输出交付模式为 Local Data Workspace Dataset，Pointer 为 `/rows`。完整业务行留在 Odoo；LLM 只收到 Dataset 引用及有界元数据。

## 5. 权限与关联

适配器以当前用户 ORM 读取产品、移动和相关记录；现有 Dispatcher 在调用时重新检查 API 启用、可信 handler 绑定、`agent.use`、ACL/Record Rules 及 API 源授权。Dataset manifest 记录 API Code、原始参数、公司范围及授权范围摘要；Dataset Owner、Run、TTL、访问复核和派生权限沿用已有 Workspace 机制。

API01 对账键为产品、批次/序列号、内部货位、托盘、产品库存单位。对 API02 或更粗粒度问题，应先按产品/货位/单位汇总年龄层；不得先 Join 一对多数据后直接累加造成重复。数量不可跨单位相加。

## 6. 验证与实施状态

自动化测试覆盖 FIFO、多次收货、出库、内部调拨、拆托/换托、经过 transit、正向盘点形成未知层、负数抵销、客户退货重新起算、UoM 转换及与 API01 正余额对账。实际 SUNRISE 测试使用 `All / SUNRISE`、用户时区 `UTC`、历史日 `2026-11-30`：3,331 条范围内完成流水，API01 正库存 673 个库存单元；API03 返回 673 个已知年龄行、0 个未知行、0 个负库存单元，已知年龄层数量按精确库存键与 API01 对账一致。实际算法耗时约 0.122 秒；运行数据和环境详见 [`API02/API03 实施与验证报告`](TV-BAPI-02-API02-API03-Implementation-and-Verification-Report-v0.1.md)。

数据集经授权的实际物化与 Workspace transform 结果、总耗时在实施报告记录。此设计不涵盖公共 Skill 建设或 TV01–TV08。

## 7. 源码依据

- [`stock_move_line_history_summary.py`](../../../../addons/stock_barcode_lite/models/stock_move_line_history_summary.py)：历史查询范围、当前用户时区日终及 API01 库存事实。
- [`stock_move_line_inventory_apis.py`](../../../../addons/stock_barcode_lite/models/stock_move_line_inventory_apis.py)：API02/API03 与 Dataset 源授权回调。
- [`test_historical_inventory_api.py`](../../../../addons/stock_barcode_lite/tests/test_historical_inventory_api.py)：自动化库存计算回归用例。
- [`business_api_registry_model.py`](../../../wd_agent/models/business_api_registry_model.py)：执行授权、输出契约和 Dataset 物化。
- [`result_set.py`](../../../wd_agent/models/result_set.py)：Workspace Dataset Owner/Run/TTL/manifest/完整物化与派生数据。

