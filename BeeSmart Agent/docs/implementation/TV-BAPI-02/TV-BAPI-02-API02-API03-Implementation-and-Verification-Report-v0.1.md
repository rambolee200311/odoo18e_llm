# TV-BAPI-02 API02/API03 实施与独立验证报告 v0.1

**日期：2026-12-20**　**数据库：`odoo18e_llm`**　**环境：现有 Docker Odoo `127.0.0.1:8070`**

## 1. 结论

| 项目 | 结果 |
|---|---|
| API02 每日库存计算、API01 对账 | PASS：自动化用例通过；真实 SUNRISE 数据在 11 月 1 日、10 日、30 日三个日终点对账一致。 |
| API03 模拟 FIFO 与 API01 正库存对账 | PASS：自动化用例覆盖指定规则；真实样本 673 个正库存单元均对账一致。 |
| Registry 注册、启用及 Dataset 配置 | PASS：API02、API03 已通过现有管理员 Registry 界面注册、审核并启用，使用 `/rows`。API01 仍启用。 |
| 实际 Dataset 完整物化和 Workspace 消费 | 单日实例 PASS：API02 519 行、API03 673 行均完整物化、Transform 后数量一致，派生授权 Manifest 保留。 |
| 月度 Dataset Workspace Transform 性能 | INCOMPLETE：月度 API02 的 15,661 行成功物化并核对行数；完整 Transform 超过约 10 分钟仍在逐页重复复核来源授权，按计划中断并回滚。 |
| 自动化回归 | PASS：模块升级后定向 Odoo 回归 26 项，0 failed、0 error。 |

本报告仅覆盖新增 API 的源码实现、独立业务正确性、Registry 和 Dataset 技术链路，不开展真实 LLM 调用、公共 Skill 创建或 TV01–TV08。综合状态为**部分通过**：API 算法与单日 Workspace 链路通过，月度大 Dataset 的下游消费性能尚未通过。

## 2. 冻结设计和实现范围

冻结设计：

- [API02 每日产品货位分布设计 v0.2 Frozen](TV-BAPI-02-API02-Daily-Location-Distribution-Design-v0.2-Frozen.md)
- [API03 产品库存库龄设计 v0.2 Frozen](TV-BAPI-02-API03-Inventory-Age-Design-v0.2-Frozen.md)

实现代码：

- [`stock_move_line_inventory_apis.py`](../../../../addons/stock_barcode_lite/models/stock_move_line_inventory_apis.py)：API02/API03 可信适配器、按当前用户的 Dataset 源授权回查。
- [`stock_move_line_history_summary.py`](../../../../addons/stock_barcode_lite/models/stock_move_line_history_summary.py)：增加内部/在途年龄层回放查询选项；API01 默认查询与口径未变。
- [`test_historical_inventory_api.py`](../../../../addons/stock_barcode_lite/tests/test_historical_inventory_api.py)：API02/API03 ORM 自动化用例。
- [`business_api_registry_model.py`](../../../wd_agent/models/business_api_registry_model.py) 与 [`business_api_registry_views.xml`](../../../wd_agent/views/business_api_registry_views.xml)：修复可信适配器选择器在含多个候选方法时不显示候选项的问题；界面显示受信方法，服务端仍校验所选方法。
- [`test_business_api_access.py`](../../../wd_agent_api_test/tests/test_business_api_access.py)：方法选择和非法方法拒绝测试。

版本为 `stock_barcode_lite 18.0.1.2.2`、`wd_agent 18.0.1.0.54`。调整 Registry 方法选择器是为管理员将 API03 绑定到 `_agent_api_inventory_age` 所必需；没有新增 API 路由或执行权限框架。

## 3. 自动化验证

升级和定向测试实际执行于现有 `odoo18e_llm`：

```text
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' stop odoo
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent,wd_agent_api_test,stock_barcode_lite \
  --test-enable --test-tags 'bapi_reg/wd_agent_api_test,/stock_barcode_lite' \
  --stop-after-init --http-port=8092 --log-level=info
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' up -d odoo
```

结果：26 项 post-install 测试，0 failed、0 error；包含每日分布逐日对账、DST 本地日边界、FIFO 年龄层、内部转移/换托、未知年龄、负数抵销、客户退货、库存单位换算及管理员方法选择校验。完整输出保存在执行机 `/private/tmp/tv-bapi-02-targeted-tests-final-r2.log`。

启动/升级日志还重复记录既有 `column.filter.field.info has no table` 注册错误；该模型错误出现在测试前的模块加载阶段，自动化测试仍全部通过。本次未修改或处理该既有环境问题。日志另有既有 Odoo `api.model create` 弃用和无语言上下文警告。

升级后只读 ORM 复核：三个 API Registry 记录均启用、Dataset Pointer 为 `/rows`；API 方法分别为 API01 `_agent_api_historical_inventory`、API02 `_agent_api_daily_location_distribution`、API03 `_agent_api_inventory_age`。模块安装版本与本报告列出的版本一致。

## 4. 真实业务数据正确性及计算性能

仅通过 Odoo ORM 读取，不使用 SQL。使用当前用户 `UTC` 时区、SUNRISE 直接分类 `All / SUNRISE`、完成移动事实范围；业务明细不进入本报告或外部模型。

| 核对项 | 真实结果 |
|---|---|
| 历史范围 | 截止 2026-11-30，共 3,331 条当前用户可访问的历史 done move line；分类精确匹配。 |
| API01 月末 | 2026-11-30 正库存 673 个精确库存单元；快照算法约 0.178 秒。 |
| API02 整月 | 2026-11-01 至 2026-11-30，共 15,661 行；计算约 0.293 秒。2026-11-30 有 519 行。 |
| API02 与 API01 对账 | 2026-11-01、11-10、11-30 三个日终点，API02 与 API01 按产品、货位、库存单位汇总后键和数量均一致；合成测试另覆盖多个相邻日及 DST。 |
| API03 月末 | 673 行已知年龄、0 行未知年龄、0 个负库存单元；算法约 0.122 秒。 |
| API03 与 API01 对账 | 对产品、批次、货位、托盘、产品库存单位逐单元核对；API03 已知+未知正数量与 API01 正余额一致。样本中未知/负库存为零，不代表真实数据覆盖了这两类边界。 |

上述计算耗时通过同一 ORM 调用窗口的 `time.monotonic()` 记录，未包括 Odoo 进程启动时间；API02 月度结果量随日期跨度增长，本次只测一个月，不据此提出跨度上限。

## 5. Registry Dataset 与 Workspace 验证

管理员通过现有 Business API Registry 界面保存了定义并审核用途、Schema 和绑定，然后启用 API。API02、API03 均选择 Local Data Workspace Dataset、`/rows`。AI 分析没有调用 Provider；定义由管理员依据源码手工审核。完整行只在 Odoo/Workspace 中处理。

在真实 Odoo ORM Dispatcher 下使用管理员、独立测试 Run Key 和相同 SUNRISE 范围验证：

| API | 请求 | Dispatcher 完整物化 | Workspace Transform | 授权/派生检查 | 用时 |
|---|---|---:|---:|---|---:|
| API02 | 2026-11-30 单日 | 519 / 519 行 | 519 / 519 行 | API Code、参数、scope digest 及派生 Manifest 保留 | Dispatch 2.458 秒；Transform 65.256 秒 |
| API03 | 2026-11-30 | 673 / 673 行 | 673 / 673 行 | API Code、参数、scope digest 及派生 Manifest 保留 | Dispatch 0.405 秒；Transform 88.010 秒 |

Workspace 设置原已启用，未更改系统设置。测试通过现有 `transform_result` 完整复制 Dataset；没有调用 Python Worker，也没有运行大模型。每次验证最后都执行 Odoo ORM 事务回滚；后续只读 ORM 复核确认 `tv-bapi-02-orm-*` 临时 Dataset Header 为 0。

### 月度 Workspace 性能限制

以 API02 全月 15,661 行尝试完整物化和 Transform。Dispatcher 已完整物化并验证 Header/存储行数一致，随后 Workspace Transform 未能在约 10 分钟内完成。调用栈表明每次分页读取 Dataset 行时，`result_set.py` 的行读取保护会重新验证来源授权；该授权回查重复扫描 3,331 条历史 move line 和相关产品/UoM 访问范围。测试被中断，ORM 事务回滚；不保留半成品 Dataset。

这不是 API02 历史余额算法问题（同一月份计算约 0.293 秒），而是大范围 Dataset 在现有 Workspace 消费路径中的授权复核成本。没有削弱权限检查或修改通用 Runtime；月度 Transform 性能需另行评估后再决定是否有必要改进。

## 6. 口径限制与待评审事项

1. API03 使用 `stock.move.line.date` 本地日期模拟 FIFO，不是精确实物年龄追踪；真实样本未产生 unknown/negative 数据，相关边界由合成测试覆盖。
2. “无法判断未知层 FIFO 位置时优先扣未知层”是代码中的保守实现约定，已在 API03 冻结稿、Registry Usage Instructions 中标出需业务确认；该顺序不是移动流水可证明的实物事实。确认前不得将其宣传为准确实物追踪。
3. API02 月度完整数据已经在临时事务中物化，但完整的大数据 Transform 未完成；若 TV 阶段需要跨月精细处理，应先评估并记录该性能限制。
4. Docker Local Python Worker 未在本阶段重验。已验证 Odoo 内的标准 Workspace Transform，不代表容器 Worker 可以处理业务数据。

## 7. 安全与环境收尾

- 源业务数据仅通过当前用户 ORM 和 Dispatcher 处理；Dataset Dispatcher 执行 enabled API 及 source-scope 的 fresh recheck。派生数据继承 Business API 授权 Manifest。
- 未运行真实 LLM，没有业务明细外传；没有直接 SQL、没有修改库存业务记录。
- 完整月度 Transform 被取消后，Python `finally` 执行 `env.cr.rollback()`；单日两个 API 验证也在回滚事务中。升级后 ORM 确认无临时 Dataset Header 遗留。
- Docker 常驻 Odoo 已恢复运行；容器内 HTTP 8069 与宿主 `http://127.0.0.1:8070/web/login` 均返回 200。

## 8. 代码版本控制说明

仓库根 `.gitignore` 排除了整个 `addons/` 目录。因此 API 适配器及库存用例目前位于工作区和挂载的 Odoo addons 中，但不会出现在根仓库的普通 `git status`/差异中；本次没有修改忽略规则，也未提交或推送。`BeeSmart Agent` 下的 Registry UI 修复、对应测试、版本文件和本报告可由根仓库追踪。发布前须沿项目既有 addon 源码/制品流程同步被忽略的 `stock_barcode_lite` 文件，避免只交付 Agent 仓库而漏掉 API 实现。

