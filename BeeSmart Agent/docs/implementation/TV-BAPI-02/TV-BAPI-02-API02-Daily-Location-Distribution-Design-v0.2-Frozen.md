# TV-BAPI-02 API02 每日产品货位分布设计 v0.2 Frozen

**状态：Frozen，批准进入开发**　**日期：2026-12-20**  
**版本关系：基于 v0.1 草案，经批准冻结。**

## 1. 目标与边界

注册通用 Business API `stock.daily_location_distribution`，按一个直接存货分类和一个连续日期区间返回每日产品、内部货位日终数量。API 只提供标准库存事实；产品/货位筛选、趋势、合并、汇总、比较及报表继续由 Local Data Workspace 处理。

保持 API01 `stock.historical_inventory` 的业务算法及两个入参不变；API02 不要求 Agent 逐日调用 API01。API02 的完整 rows 使用现有 Registry Dataset 交付，完整业务行留在 Odoo 本地。

## 2. 源码已确认及可复用能力

| 内容 | 源码事实及设计影响 |
|---|---|
| 历史快照入口 | `stock.move.line._historical_inventory_query_scope()` 已解析当前用户时区、日期日终 UTC cutoff、精确分类、当前用户公司可见的 internal locations 及 `state=done` 流水，并按 `date,id` 排序。可复用这些查询边界。 |
| 库存变动 | API01 对来源内部货位按 `package_id` 扣减，对目标内部货位按 `result_package_id` 增加；拣货类型不是筛选依据。 |
| 单位与精度 | API01 将移动数量转换到产品库存单位，按该 UoM 的 rounding 舍入并剔除零余额，保留负余额。API02 应维持相同转换与精度。 |
| 分类与权限 | 分类通过完整路径优先、唯一名称回退精确匹配；查询使用当前用户 ORM、公司及内部货位范围。不得引入 `sudo()` 业务读取。 |
| 完整数据交付 | Registry 已支持 `direct/dataset`、RFC 6901 JSON Pointer、输出 Schema 转 Dataset 列、可信 Dataset 授权回查及现有 Workspace 消费链路。API02 可注册为 `dataset` 并将 `/rows` 物化。 |

现有 API01 的 Dataset 授权回调为 `_agent_api_historical_inventory_authorize_dataset`，范围指纹包含用户、公司、日期、时区、分类、内部货位、流水及相关产品/批次/托盘/UoM。API02 与同一流水范围相近，但有日期区间，仍建议提供对应的 API02 授权回调并纳入 `date_from/date_to` 和实际读取关系；沿用 Dispatcher 的 fresh authorization、`agent.use`、当前用户 ACL/Record Rules、Dataset Owner、Run、TTL、公司及派生授权边界。

## 3. 冻结 API 契约

### 3.1 入参

| 名称 | 类型 | 含义 |
|---|---|---|
| `inventory_category` | string | 与 API01 相同的分类输入及精确匹配语义；仅直接属于该分类的产品。 |
| `date_from` | date / `YYYY-MM-DD` | 开始日，按当前用户时区解释，包含该日。 |
| `date_to` | date / `YYYY-MM-DD` | 结束日，按当前用户时区解释，包含该日；必须不早于 `date_from`。 |

不增加产品、货位、托盘、批次或拣货类型筛选参数。日期区间长度不设预置限制；按实际数据验证性能并如实报告。

### 3.2 输出结构建议

建议输出外层元数据和 `rows`。Dataset Pointer 配置为 `/rows`。明细行采用扁平 Schema，避免 Dataset 投影依赖嵌套显示路径：

| 字段 | 类型 | 粒度/来源 |
|---|---|---|
| `inventory_date` | date | 用户本地时区的库存日 |
| `product_id` | integer | `product.product` |
| `product_code` | string | 与 API01 一致，default_code 优先、barcode 回退 |
| `product_name` | string | 产品显示名 |
| `location_id` | integer | `stock.location` |
| `location_path` | string | 内部货位 `complete_name` |
| `quantity` | number | 产品库存单位下该日终数量 |
| `uom_id` | integer | 产品库存单位 |
| `uom_name` | string | 产品库存单位名称 |
| `is_negative` | boolean | 负库存标记，便于识别异常 |

外层建议携带 `date_from`、`date_to`、`timezone`、分类标识、`row_count`、负库存行数及简短异常摘要。不得将完整 `rows` 放在模型可见返回中；现有 Dataset Function 只向 LLM 返回 result_ref、Schema、记录数、API 摘要及查询条件。

## 4. 冻结计算口径

1. 用当前用户时区把 `date_from` 的本地日初及 `date_to + 1` 的本地日初转成 UTC 边界；处理夏令时切换时按本地日历日转换，不假设每天恒为 24 小时。
2. 一次性读取查询范围内分类的全部已完成 `stock.move.line` 历史流水，截止 `date_to` 日终，按 `date,id` 排序。通过单次时间序列累积余额，在每个本地日期结束时记录快照；开始日前流水用于形成期初余额。无需对每一天重查历史或重复调用 API01。
3. 变动方向完全复用 API01：来源货位属于授权内部货位则扣减；目标货位属于授权内部货位则增加。内部→内部同时处理两端。非内部/在途货位不输出；只在内部货位维度保留各自余额。
4. 为确保与 API01 对账：内部运行余额先保留 API01 粒度 `(product, lot/lot_name, location, package, product_uom)`，按 UoM rounding 得到日终各库存单元余额、剔除精度零后，再把 lot 和 package 汇总为 API02 的 `(date, product, location, product_uom)`。若在更粗粒度先舍入，可能因多次舍入而与 API01 逐行合计不同。
5. 输出日终数量统一为产品库存单位；负余额保留并标记。重复维度唯一键为 `(inventory_date, product_id, location_id, uom_id)`。API02 不返回 lot、serial 或 package 明细，不统计托盘/批次数量。

## 5. API 与数据集关系及去重

| 数据 | 行粒度 | 与其他 API 的关联规则 |
|---|---|---|
| API01 历史库存 | 产品 × 批次/序列号 × 货位 × 托盘 × 单位（单日） | 对账 API02 前，先按产品、货位、单位汇总，不能直接与 API02 明细行 Join 后再求和。 |
| API02 每日分布 | 日期 × 产品 × 货位 × 单位 | API03 对账/关联前保持日期、产品、货位、单位一致。 |
| API03 库龄（另稿） | 产品 × 批次/序列号 × 货位 × 托盘 × 入库层日期 × 单位（单日） | 先在库龄层粒度保留记录；需要与 API02 对账时先按产品、货位、单位汇总，避免多层 Join 放大数量。 |

货位与产品优先以整数 ID 关联，名称仅供显示；单位必须进入数量关联键，禁止相加不同单位的数量。API02 的 Dataset 保留 API Code、原始入参、查询授权范围、Schema、摘要和完整行数，复用现有 Business API Dataset manifest。

## 6. 实施与验证状态

API02 已实现为 `_agent_api_daily_location_distribution`，使用当前用户的历史查询范围并在单次时间序列扫描中生成每日快照；Registry 配置为 Dataset `/rows` 并已启用。自动化合成数据测试覆盖 DST、多个日期的库存方向、托盘变动及 API01 同日分组对账。

实际 ORM 验证使用 SUNRISE 直接分类 `All / SUNRISE`、当前用户时区 `UTC`、2026-11-01 至 2026-11-30：3,331 条范围内 done move lines；API02 共 15,661 行，11 月 10 日为 519 行。11 月 1 日、10 日和 30 日三个对账点均与 API01 同日结果按产品、货位、库存单位汇总后完全一致。API02 计算耗时约 0.293 秒；Dataset 实际物化和 Workspace transform 耗时以实施报告为准。日期跨度不设产品限制，本次实际性能证据只覆盖一个月。

## 7. 源码依据

- [`stock_move_line_history_summary.py`](../../../../addons/stock_barcode_lite/models/stock_move_line_history_summary.py)：查询范围及 API01 历史库存方向、汇总、UoM、零/负值。
- [`stock_move_line_inventory_apis.py`](../../../../addons/stock_barcode_lite/models/stock_move_line_inventory_apis.py)：API02 时间序列计算和 Dataset 源授权回查。
- [`test_historical_inventory_api.py`](../../../../addons/stock_barcode_lite/tests/test_historical_inventory_api.py)：新增 API02 DST、逐日 API01 对账和库存流转回归用例。
- [`business_api_registry_model.py`](../../../wd_agent/models/business_api_registry_model.py)：第 341–350 行交付模式与 Pointer；第 637–682 行运行时契约；第 856–904 行授权后完整 rows 的 Dataset 物化。
- [`result_set.py`](../../../wd_agent/models/result_set.py)：本地物化、source metadata、行数校验与返回引用。

## 8. 冻结结论

已批准：三个入参和上述输出结构保持；复用 API01 历史库存口径；任意日期 API02 必须等于 API01 同日结果按产品、货位及库存单位汇总后的结果；不设预置日期跨度限制，以实际数据验证性能。使用现有 Dataset 模式与 `/rows` Pointer。本冻结设计不改变 API01 契约或实现。
