# Business API → Local Data Workspace 通用交付实施报告

日期：2026-12-19  
环境：现有 Docker Odoo 8070 / odoo18e_llm  
状态：已实施并完成定向自动化验证；等待人工验收

## 1. 实施范围

- Business API Registry 增加 Direct / Dataset 交付模式及 JSON Pointer 明细路径。默认仍为 Direct，既有 API 调用保持兼容。
- Dataset 模式校验完整输出 Schema，按管理员配置的明细路径完整读取对象行并物化至 Local Data Workspace；不抽样、不静默截断。只向模型返回 Dataset 引用、字段结构、行数和有界摘要。
- Workspace 授权清单增加可信 Business API 来源及查询参数信息；创建记录关联当前 Owner、Run、公司范围和 TTL。Dataset 读取沿用当前授权重新核验；派生结果继承来源授权。
- 复用现有 Result Set/Row、Local Python Worker、Dataset View 与 Odoo 附件机制，新增本地 Dataset XLSX 导出路径。
- Worker 在本次 Docker 验收时需临时使用已批准的 Compose privileged 覆盖，原因是默认容器环境无法启动所需 Podman Worker。验证后已按基准 Compose 重建 Odoo，并检查 Privileged=false。没有将临时覆盖写入正式 Compose。

## 2. 主要源码

- BeeSmart Agent/wd_agent/models/business_api_registry_model.py：注册配置、模式校验和 Dispatcher 结果处理。
- BeeSmart Agent/wd_agent/models/result_set.py：Workspace Dataset 来源授权、Owner/Run/TTL 及读取时授权复核。
- BeeSmart Agent/wd_agent/models/agent_runtime.py：API Function 交付、Worker、Dataset View 和 XLSX 本地附件流程。
- BeeSmart Agent/wd_agent/views/business_api_registry_views.xml：管理员配置界面。
- BeeSmart Agent/wd_agent/__manifest__.py：版本升至 18.0.1.0.53 并声明 JSON Schema 依赖。
- BeeSmart Agent/wd_agent/tests/test_local_dataset_xlsx.py 与 BeeSmart Agent/wd_agent_api_test/tests/test_business_api_dataset_delivery.py：新增定向测试。

## 3. 验证结果

运行配置（通过 Odoo ORM 设置/核对）：Local Data Workspace 已启用；Registry 中 stock.historical_inventory 设为 Dataset，明细 JSON Pointer 为 /rows，API 已启用；Worker image 为 localhost/wd-agent-worker:ipcc03-l2-probe，Podman 路径为 /usr/bin/podman。

| 检查 | 结果 |
|---|---|
| Python 编译及 XML 解析 | 通过 |
| Odoo 原生定向测试 | 10 项通过，0 失败，0 错误；含真实本地 Worker 集成 |
| 历史库存计算既有测试 | 5 项通过 |
| 全量结果物化 | TV01、03、04、05 的来源 Dataset 实际记录数均与 API 返回行数一致 |
| LLM 数据边界 | Provider Function 输出为引用和有限元数据；完整行留在本地 Workspace，未调用 Hosted CI |
| 本地 XLSX | TV05 生成真实 Odoo 附件；XLSX ZIP 完整，汇总与明细工作表行数及 ORM 核对结果一致 |
| 恢复服务 | 基准 Compose 下 Odoo 容器运行，Privileged=false；8070 登录页启动后返回 HTTP 200（见最终恢复检查） |

## 4. 约束与限制

- 本地 Worker 的 Docker 沙箱要求使本次临时验证容器需 privileged；最终常驻 Odoo 已恢复非 privileged。人工验收时 Worker 是否仍可持续执行，应结合 Registry/Workspace 当前配置检查。
- TV02 未调用历史库存 API，原因是 Agent 两次通过 discover_models 后向用户询问分类完整路径；该项记为 FAIL，不用人工提供技术指引后重跑。
- TV04 的实际选定数据在产品/货位比较粒度没有单侧键，因而没有实证覆盖缺失侧补零。已测的 60 个比较结果均与独立 ORM 计算一致，但该验收点仍为 INCOMPLETE。
- 本轮完整 TV 尚未整体通过；不关闭 CC，等待人工验收及后续 TV02/TV04 验收决策。

## 5. Provider 使用总计

31 Responses、30 Function Calls；160,507 input、139,615 cached input、11,292 output、5,854 reasoning tokens；总耗时 177,190 ms；记录成本 USD 0.009651325，低于 USD 5 上限。Hosted CI 调用 0 次。每项详细数据见 TV01-Validation-Report-20261219.md 至 TV05-Validation-Report-20261219.md。
