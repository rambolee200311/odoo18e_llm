# TV-BAPI-02 — Local Data Workspace 授权回查性能整改报告 v0.1

日期：2026-12-20  
状态：整改及定向验证完成，等待评审；TV01–TV08 未开始。

## 1. 结论

已修复 Dataset Row 读取对同一 Header、同一批次逐行重复执行完整来源授权复核的问题，并收窄了分页查询时被扫描的 Header 范围。普通 Dataset 读取每次 ORM 操作仍重新检查当前 Owner、TTL 及来源授权；Dataset View 的一次同步 RPC 只复用刚刚由 Action Resolver 完成的授权结论，退出该 RPC 后即失效。没有跨任务或长期授权缓存。

经同一 SUNRISE 数据样本的 Docker ORM 基准记录，Transform 从分钟级降为秒级；安全定向测试覆盖 Owner、TTL、Workspace 开关、API 禁用、派生 Dataset、只读访问及单页授权回查次数。Docker 内 Local Python Worker 仍受 rootless Podman image store 检查限制，未将该项记作通过。精确三组样本在修复后的 Worker 耗时因此仍属未验证。

## 2. 调查与修改

### 2.1 根因

`wd.agent.result.row` 的 `_check_direct_row_access()` 先为当前用户检查 Header 来源授权，之后原实现又按 Row 逐条复核来源授权；一个 N 行页面因此可能触发 N 次同一完整来源扫描。`_search()` 同时会检查当前用户的活动 Header；对于带精确 `result_set_id` 的 Dataset 分页，这会扩大到不相关 Header。Transform、UI 复合读取及导出通过 ORM 的 search/read 组合，进一步放大重复工作。

### 2.2 最小修复

- [result_set.py](../../../wd_agent/models/result_set.py)：按当前查询域安全提取精确 Header 候选集；候选约束始终作为原域的额外 AND 条件，未知、否定或无法安全缩小的域退回全量授权检查。批量 Row 检查按不同 Header 一次检查，不再逐行检查。
- [result_set.py](../../../wd_agent/models/result_set.py)：`search_read` 与 `web_search_read` 在同一同步 ORM 操作内复用一次 Header 复核。上下文范围绑定当前 UID 和明确 Header ID，并在操作结束时复位；下一页、下一 RPC、其他 UID 或其他任务均不能继承。
- [agent_action_security.py](../../../wd_agent/controllers/agent_action_security.py)：Dataset Action 每次读取 RPC 仍先解析并新鲜验证 Action、Owner、TTL、来源 Manifest 和资源登记；仅在这次同步 `call_kw` 中传递已验证 Header。下一次分页/读取请求重新走 Resolver。
- [agent_runtime.py](../../../wd_agent/models/agent_runtime.py)：Transform 开始时只验证 Header 的 Owner、Run 和 TTL；计数及每页来源 search 都执行当次新鲜来源授权。页内只对当前用户 ACL/Record Rules 已允许的精确 Row ID 读取一次，避免同一页再做一遍来源全扫描；不同页不共享授权判断。
- [agent_runtime.py](../../../wd_agent/models/agent_runtime.py) 和 [test_local_dataset_xlsx.py](../../../wd_agent/tests/test_local_dataset_xlsx.py)：导出支持 ORM 返回的 Python `date`/`datetime` 对象以及既有 ISO 字符串，不再在完整日期数据集导出时因类型差异失败。
- [local_script_executor.py](../../../wd_agent/models/local_script_executor.py)：Worker 的 `_dataset_page()` 每个页边界重新验证 Header Owner/Run/TTL，再对来源 Manifest 做一次新鲜检查，然后读取当前页。该路径按页复核、不是按行复核；源码审查未发现 Worker 自身逐行重复扫描。
- Dataset View 与 XLSX 同样以页为授权边界：View 每个 UI RPC 先做 Action/来源复核；XLSX 每个页先重新解析 Header，再以内部批量读取取页。没有跨页缓存；页内行读取不再重复来源回查。

`wd_agent` Manifest 当前版本为 `18.0.1.0.57`。未修改 API01/API02/API03 库存业务计算规则及口径。

## 3. 性能记录

测量环境为本地 Docker Ubuntu 24.04 ARM64 Odoo 18，现有 `odoo18e_llm`，相同 SUNRISE 业务范围及用户上下文。调用为 Odoo ORM、本地计时，无真实 LLM。基线取同一数据范围整改前实际计时记录；整改后 API/Transform/XLSX 数值在 `.56` 代码状态下测得，随后 `.57` 只增加 Dataset View 单 RPC 授权复用，不改变这些计算阶段。表内秒数为阶段耗时，可能受容器及共享开发机负载影响。

| 工作负载 | 行数 | 整改前 Transform | 整改后完整物化 | 整改后 Transform | 分页 / 来源授权回查 |
|---|---:|---:|---:|---:|---|
| API02 单日 | 519 | 65.256 s | 2.574 s | 0.326 s | 2 页；Transform 计数 1 次 + 每页 1 次，共 3 次 |
| API03 月末 | 673 | 88.010 s | 0.422 s | 0.354 s | 2 页；Transform 计数 1 次 + 每页 1 次，共 3 次 |
| API02 月度 | 15,661 | 超过约 10 分钟后中止 | 5.834 s | 5.680 s | 32 页；Transform 计数 1 次 + 每页 1 次，共 33 次 |

API02 单日 Transform 约快 200 倍；API03 月末约快 249 倍；月度 Transform 相对基线下界超过约 105 倍（基线未完成，仅能给出下界）。基线没有保存来源回查次数计数器，故不推算基线具体回查次数；源码路径已确认其按 Row 重复扫描。

| 其他阶段 | 记录 |
|---|---|
| API02 月度完整 XLSX | 2.747 s；715,055 bytes；33 次新鲜来源复核（初始 Header 检查 1 次 + 32 个读取页各 1 次）；完整列和日期字段正常导出 |
| Dataset View（整改前） | 519 行数据的 80 行页面 ORM 探针：0.287 s、4 次来源回调 |
| Dataset View（整改后） | 自动化断言确认 `web_search_read` 一次复合页面调用中来源检查 1 次；Controller 已完成新鲜 Action/来源验证时，内层页面 ORM 不再重复调用来源回调。不同 UI 页面仍分别复核。未取得修复后真实浏览器首屏完整计时，故不报告修复后 View 延迟数值 |
| Local Python Worker（Docker） | 实际回归失败于 `The rootless Podman image store could not be checked`，Worker 未开始执行，故没有合法 Worker 耗时或行数结果 |
| Local Python Worker（Ubuntu 8091 历史探针） | 历史记录为 673 行输入、1.177 s Worker、5 次 Worker ORM RPC、3 次来源复核，但当时部署为 `wd_agent 18.0.1.0.53`，不是本次 `.57`；仅作环境参考，不视为整改后验证 |

物化每页使用既有固定页大小；Transform 的 `batch_count` 与读取授权回查次数分别计数。XLSX 和 Worker 的授权复查随实际数据页执行，不跨页缓存。Worker 的代码路径确认到“每页一次”，但因本地 Podman 运行失败，缺少本次版本的实际运行计数。

## 4. 一致性及安全回归

### 4.1 自动化结果

在既有 Docker Odoo/`odoo18e_llm` 上通过 Odoo 原生测试机制执行；One-shot 前停止常驻 Odoo 8070，命令结束后自动恢复。

| 验证 | 结果 |
|---|---|
| Result Set Header/Row（排除含 SQL 的两个用例） | `0 failed, 0 error(s) of 6 tests`；覆盖 Owner、TTL、Workspace 开关、只读及清理访问边界；日志 `/private/tmp/tv-bapi-02-result-set-non-sql-regression.log` |
| Business API Dataset + XLSX 定向回归（排除 Docker Worker 用例） | `0 failed, 0 error(s) of 4 tests`，其中 Dataset 授权/撤权用例 3 项、XLSX 日期导出 1 项；日志 `/private/tmp/tv-bapi-02-non-sql-regression-final.log` |
| Business API Dataset 定向用例独立运行 | `0 failed, 0 error(s) of 3 tests`；覆盖 Dataset 来源回查、复合页面一页一次回查、API 禁用后原始及派生 Dataset Header/Row 被拒绝；日志 `/private/tmp/tv-bapi-02-api-dataset-regression-nonworker.log` |
| Dataset 类完整用例（含 Worker 集成） | 3 项通过、1 项在 Worker 启动前因 Docker rootless Podman 环境错误失败；日志 `/private/tmp/tv-bapi-02-api-dataset-regression-final.log`。该失败是环境限制，不计产品回归通过 |
| HTTP Controller 原有只读边界测试筛选 | 本轮命令实际选择 0 个测试，不计通过。该历史测试类的 `setUpClass` 含直接 SQL，未执行该类；避免以测试名筛选误报结果 |
| Python 编译 | 修改的 Python 文件已通过 `py_compile` |

最终 `.57` 的严格无 SQL 定向回归为上述两次 Odoo 原生测试运行，共 10 项通过。测试筛选明确排除 `TestWdAgentResultSetStorage.test_models_have_no_relation_fields_or_database_foreign_keys` 与 `test_integer_and_float_null_round_trip_is_distinct_from_zero`，因为既有测试体包含 `env.cr.execute(SELECT ...)`。

执行偏差：更早的 `/private/tmp/tv-bapi-02-workspace-targeted-tests-r7.log` 曾按整个 `TestWdAgentResultSetStorage` 类运行，实际触发了上述两个既有只读 SQL 查询断言，虽然该次结果为 10 项通过，仍不符合本任务的禁 SQL 要求，故不作为本报告的合规验收结果。执行期间没有 SQL 写操作、没有 Odoo 业务数据变更；之后使用排除这两个测试的方法重新运行，得到上表的 6 + 4 项通过。完整类中 Worker 用例单独仍受 Podman 环境限制。该筛选失误如实保留，不将其包装为“未运行 SQL”。

### 4.2 保留的授权边界

- API 禁用和来源权限撤销在后续 Header/Row 读取、Transform 页及新的 View RPC 中重新检查，不会因之前的页面授权持续有效。
- 派生 Dataset 继续携带来源 Manifest；API 禁用后源 Dataset 与派生 Dataset 均拒绝读取。
- Owner、Run、TTL、公司上下文以及当前用户 ACL/Record Rules 检查保留。Transform 对 Row 的 ORM `search` 仍以当前用户执行并遵守 ACL/Record Rules；随后只读取这次已授权的 Row ID。
- 授权复用仅限一个同步 ORM 调用范围，并按 UID 与 Header ID 绑定；没有跨请求、跨任务的授权缓存。Owner/TTL 在范围内仍受数据库条件约束。
- 不能安全推导候选 Header 的 Domain 会退回全量来源授权检查，不会因优化放宽可见 Row 范围。

### 4.3 已知未完成验证

1. 本地 Docker Odoo 内 Worker 无法读取 rootless Podman image store。Ubuntu 8091 存在历史 Worker 成功证据，但部署源码为 `.53`，未以本次 `.57` 复验。故“修复后 Worker 处理耗时及回查计数”尚未通过验收。
2. 没有取得整改后真实 Dataset View 页面端到端耗时；目前验证 ORM 复合读取的授权回查次数与 Controller 单请求作用域。
3. 本次三种规定规模中的 15,661 行数据已完成 Dataset 完整物化、Transform 和 XLSX 测量；没有在修复后使用真实 Worker 对这三组完整 API02/API03 Dataset 逐一执行 Python 处理。
4. 测试日志重复出现 `Model column.filter.field.info has no table` Registry 错误日志，但测试进程按 Odoo 测试结果正常退出。该环境既有问题未在本次性能范围内处理。

## 5. API02/API03 数据一致性范围

- API02 单日与 API03 月末行数分别为 519、673；本次性能测量验证完整 Dataset 物化、分页 Transform、导出行数和 XLSX 文件生成。
- API02 月度 15,661 行完成完整物化、Transform 与 XLSX 导出。
- API03 “已知 + 未知库龄层数量与 API01 同库存单元正余额一致”、单日 API02 对 API01 汇总对账、库存移动的独立正确性证据沿用 [API02/API03 实施与验证报告](TV-BAPI-02-API02-API03-Implementation-and-Verification-Report-v0.1.md) 中既有 Odoo 自动化及独立业务测试；本次未改库存算法，也未再次调用库存业务 API 重算三个基准数据集。因此本报告不声称重新完成新的跨 API 逐行哈希对账。
- API03 模拟 FIFO 对“未知库龄层优先扣减”的约定按已接受的规则保留；结果仍是模拟分配，不宣称精确实物追踪。

## 6. `stock_barcode_lite` 源码版本与发布风险

检查结果：API02/API03 实现文件当前存在于工作区 `addons/stock_barcode_lite`，模块 Manifest 标识为 `18.0.1.2.2`；但仓库根 `.gitignore` 第 9 行忽略整个 `addons/`，`git ls-files -- addons/stock_barcode_lite` 没有追踪文件，该目录也无独立 `.git` 元数据。当前 Agent 离线包构建资料中没有发现 `stock_barcode_lite` 来源或纳入该模块的发布步骤。

因此该 addon 的代码虽可在当前 Docker 环境挂载运行，却没有从本 Git 仓库到正式制品的已验证追踪链。本次未改 `.gitignore`、未复制源码、未生成制品或推送代码；在将来发布 API02/API03 前，必须按项目正式 addon 源码/制品归属补齐追踪与发布证据，不能仅凭 `wd_agent` 版本或离线包认为 API 实现已包含。

## 7. 环境状态与证据

- Docker Odoo `8070`：本次最终自动化回归后已恢复运行，`http://127.0.0.1:8070/web/login` 返回 HTTP 200。
- Ubuntu 非生产 Odoo `3.79.7.8:8091`：HTTP 200；本次仅清理此前临时检查目录 `/tmp/tvbapi02-performance`，未修改远端源码、Registry、数据库记录或 Odoo 服务。Worker 容器检查无残留。
- 不新建容器或数据库；复用现有 Docker Odoo 和 `odoo18e_llm`。没有调用真实 LLM 或修改正式库存记录。
- 核心代码与测试改动见第 2 节。性能原始日志位于本机 `/private/tmp`，非仓库长期归档；本报告是持久汇总。自动化测试日志：
  - `/private/tmp/tv-bapi-02-workspace-targeted-tests-r7.log`
  - `/private/tmp/tv-bapi-02-api-dataset-regression-nonworker.log`
  - `/private/tmp/tv-bapi-02-api-dataset-regression-final.log`

## 8. 评审建议

授权回查粒度优化和定向安全回归完成，可供评审。Worker 的修复后性能证据、修复后真实 Dataset View 端到端延迟、三组完整 Dataset 在 Worker 上的实际处理，仍需标为未验证；在这些限制确认或补测完成前，不应将其描述为全链路性能验收通过。TV01–TV08 仍未开始。
