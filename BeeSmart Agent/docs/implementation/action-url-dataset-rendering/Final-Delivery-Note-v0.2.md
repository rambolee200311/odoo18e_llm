# Action URL v0.2 收尾交付说明

状态：**CLOSED**（最终交付评审通过）  
日期：2026-12-20（Asia/Shanghai）  
源代码版本：`wd_agent 18.0.1.0.60`  
环境：现有 Docker Odoo `http://127.0.0.1:8070`，数据库 `odoo18e_llm`

## 交付状态

Action URL v0.2 实施、15 项目标自动化测试及 TV01–TV03 真实 Agent 任务验收结果已提交。三条 Run 的模型、Responses、Function 计数、Token、耗时和费用已从 Usage Ledger 通过 Odoo ORM 补齐。TV02 实际 Dataset 的 20 条来源记录已逐条核对入库时间。8070 服务已恢复，真实 Agent 页面仍可由 Administrator 复核。

报告：

- [实施报告 v0.2](Implementation-Report-v0.2.md)
- [自动化测试报告 v0.2](Automated-Test-Report-v0.2.md)
- [真实任务验收报告 v0.2](Real-Agent-Task-Acceptance-Report-v0.2.md)
- [离线快速重打包检查记录](offline-package-repack-check-v0.2.log)

## 1. Business Mapping 与离线包生命周期

三个当前源码 Mapping 均包含 `wd_agent_actions` 配置：

- [`inbound_order.md`](../../../wd_agent/mappings/inbound_order.md#L23)
- [`outbound_order.md`](../../../wd_agent/mappings/outbound_order.md#L23)
- [`stock.md`](../../../wd_agent/mappings/stock.md#L23)

现有离线构建会把整个 `wd_agent` addon 目录复制到 `source/wd_agent`，复制排除项仅为 `__pycache__`、`*.pyc`、`.DS_Store` 和 `._*`，不会排除 `mappings/*.md`。全新数据库安装时，manifest 的 `post_init_hook` 调用 `_migrate_static_knowledge()`，从随包 Mapping 文件创建并发布 Knowledge Catalog 版本，无需管理员再导入一次。

已有系统执行离线 `--upgrade` 时，安装器更新 addon 源码并运行 Odoo 模块升级；`post_init_hook` 不会因模块升级再次执行。当前 `.60` 也没有新增 Knowledge Catalog post-migration。`_migrate_static_knowledge()` 对已存在而内容不同的 Catalog 记录会记为 conflict 并保留已发布版本，不会覆盖。因此已有系统必须由系统管理员将更新 Mapping 导入为 Draft 并发布，或在 Knowledge Catalog 中建立/编辑 Draft 后发布。现有 Transfer 界面的 ZIP 导入是“导入为 Drafts → Confirm and Publish”两步；离线安装 `.tar.gz` 本身不是该 Knowledge ZIP。

## 离线制品现状

正式 `.60` 完整包已使用现有 Ubuntu 主机 `ubuntu@3.79.7.8` 构建完成。构建器报告环境为 Ubuntu 24.04 amd64，目标 Python 3.12.3；构建时复用了该机已有 `/home/ubuntu/beesmart-cc03/venv-18.0.1.0.33/bin/python` 的 pip 24.0 下载 CPython 3.12 wheel，没有安装系统 pip。打包结果包含 21 个 wheel、94 个 `.deb` 及 Linux amd64 Worker 镜像。

- 离线包：[BeeSmart-Agent-18.0.1.0.60-linux-amd64-offline.tar.gz](../../../deployment/dist/BeeSmart-Agent-18.0.1.0.60-linux-amd64-offline.tar.gz)
- 包内版本：`wd_agent 18.0.1.0.60`；源码提交标识 `5f7d95e`，`source_tree_was_modified=dirty`，源码树 SHA-256 `ca7613e61cf393aa0c52b7ca06b2423d17a6a0121de18149b1a5cc3fd4a03be2`
- 当前源码 [`__manifest__.py`](../../../wd_agent/__manifest__.py) 与发布配置 [`deployment.conf`](../../../deployment/deployment.conf) 均已对齐 `18.0.1.0.60`；Worker 标签为 `localhost/wd-agent-worker:18.0.1.0.60`。
- 离线包 SHA-256：`603a8c84f2d28575d24d1ed04295f09abc023db2989fab71608fb34acdb0426f`
- 包内 `verify.sh --checksums-only`：`PACKAGE_CHECKSUMS=PASS`
- 包内完整 requirements 与 lock 包含 `openai==2.54.0`、`jsonschema==4.26.0` 及解析后的 wheel 集；`requirements-python312-constraints.txt` 保留 `typing_extensions~=4.14.0`。`version.json` 的兼容字段 `python_requirements` 仍只记录 `openai==2.54.0`，完整依赖以 requirements、lock 和 wheelhouse 清单为准。
- `inbound_order.md`、`outbound_order.md`、`stock.md` 均在归档内，均包含 `wd_agent_actions`，与当前源码字节一致；整包 checksum 覆盖通过。

首次完整构建后发现生成器 README 对 `--upgrade --skip-backup` 的说明过时。已依据安装器实现和 `.51` 验收记录修正文案，再用官方 `prepare --repack --include-deployment-tools` 从完整 `.60` 基包重打包。最终重打包校验通过，Deb、Wheel 和 Worker 镜像内容复用原完整构建；最终 README 明确默认备份及显式跳过备份时的回滚限制。

为避免将旧已发布 Mapping 内容误导出，Knowledge Transfer ZIP 从三个随 `.60` 发布的源 Markdown 及 `_static_knowledge_specs()` 中的静态目录元数据生成，采用现有 `beesmart-agent-knowledge` schema v1、Manifest 字段、稳定对象路径及 SHA-256 语义。没有写入 Odoo Catalog 或其他数据库。

每个对象的 `source_version_no=1` 对应静态 Knowledge 首次 seed 的版本号；目标环境导入时由现有 Transfer 逻辑创建目标 Catalog 的下一个 Draft 版本，仍须管理员确认发布。

- Knowledge ZIP：[BeeSmart-Agent-18.0.1.0.60-Mappings-Knowledge-Transfer.zip](../../../deployment/dist/BeeSmart-Agent-18.0.1.0.60-Mappings-Knowledge-Transfer.zip)
- SHA-256：`5b5f0a4bdc543125038f698d70bb95a1ba14a2451d6ebbcafd750d5dad208eef`
- 包含 `mapping.inbound_order`、`mapping.outbound_order`、`mapping.stock` 三份 Mapping；manifest、Markdown 哈希、对象路径与 ZIP 完整性检查通过。

全新安装时，`post_init_hook` 会从离线包中的 Markdown 自动创建并发布静态 Mapping，不用导入 ZIP。已有系统升级不会重跑 `post_init_hook`；管理员需在 **Knowledge Transfer** 上传 ZIP、执行 Preview、Import as Drafts，再确认 Publish。离线 `.tar.gz` 与 Knowledge ZIP 是两个独立制品。

简短操作步骤及两个制品校验值已更新在[生产安装操作说明](../../../deployment/BeeSmart-Agent-Production-Install-Operations-Guide.md)。本次仅构建、校验并交付制品，没有在 Ubuntu 安装该包，没有修改 Odoo 服务或数据库；现有远端 rootless Podman 缓存中有构建出的 `.60` Worker 镜像标签。

## 2. 浏览器 Origin 的可信边界

`/wd_agent/send` 是 `auth="user"` 且 `csrf=True` 的 POST。控制器在消息请求期间读取 HTTP `Origin` 与 `host_url`，放入服务端创建的 SSE Runtime 环境；提示词和 `business_context` 不能直接设置这两个运行时字段。Runtime 规范化协议、Host 和端口，`web.base.url` 不同则记录 `runtime_base_url_origin_mismatch`，本次没有改系统参数。

但 `Origin` 仍是 HTTP 请求头，并非签名后的服务器身份声明；本 Runtime 没有将其与 Host 做白名单或相等性校验。正常浏览器会自行设置 Origin，标准页面脚本不能任意覆盖，但持有有效用户凭证/CSRF token 的非浏览器客户端可以伪造该请求头。因此它的边界是**已认证请求携带的链接生成上下文**，不是认证因子、权限凭证或不可伪造的公开域名证明。若恶意认证客户端指定其他 HTTP(S) Origin，影响的是生成 URL 的主机值；不会赋予 API、Action 或记录权限，但可能造成误导链接。

本地复验中 `web.base.url=http://localhost:8091`，浏览器和请求地址为 `http://127.0.0.1:8070`。Runtime 选择后者并记录配置差异；TV01–TV03 的代表性绝对链接均在浏览器中打开了对应单据，配置保持不变。生产环境的公开域名仍应由 Odoo/反向代理的 Host 约束保证；本次未改变代理或域名配置。

## 3. TV02 入库日期口径

实际 TV02 Dataset Header 3568 记录：`world.depot.inbound.order`、`i_datetime desc, billno desc`、`limit=20`、`offset=0`，`completeness_scope=query_window`。通过该 Dataset 的来源授权清单取得 20 个确切来源 ID，以 Odoo ORM 逐一对比关联 Picking，结果 **20/20 `i_datetime` 与 `stock_picking_id.date_done` 相等**。首行 `IO202605150289` 对应根单 ID 1312、Picking ID 4131；存储 UTC 时间相同，界面时区显示同为 `2026-05-18 19:36:17`。

源码中 `i_datetime` 是只读存储字段，由 `cron_update_inbound_date()` 在找到关联 Picking 且 `date_done` 有值时复制；它不是实时 related/computed 字段。此次已验收窗口业务口径一致。若今后任务必须保证任意时点的“最近完成”，`stock_picking_id.date_done` 是原始完成事实，需留意 `i_datetime` 可能受定时同步延迟影响。本次没有改业务逻辑或重新执行 LLM。

## 4. Usage Ledger 补采汇总

三条 Run 均为 `gpt-6-luna`，`usage_status=complete` 且 `cost_status=complete`。详细 Thread/Message/Run ID 与逐项统计见[真实任务验收报告](Real-Agent-Task-Acceptance-Report-v0.2.md)。合计 23 Responses、20 Function Calls、Input 375,150（其中 Cached 332,869）、Output 8,601（其中 Reasoning 5,572）、Total 383,751、Run 耗时累计 123.856 秒、费用 **USD 0.012912590**。Cached 和 Reasoning 是子项，不与父项重复累加。

本次补采通过现有 Docker Odoo Shell 的 Odoo ORM 只读查询完成，事务回滚；没有直接 SQL，没有修改业务数据，也没有新增真实 LLM 调用。

## 发布判定

**功能及真实任务验证：通过。`.60` 离线制品：已构建并校验。Knowledge Transfer ZIP：已生成并校验。任务状态：CLOSED。生产安装及 Knowledge 发布：未执行。** 本次构建源树带有工作区修改，制品清楚记录 `source_tree_was_modified=dirty`；推送或正式生产发布前应按发布流程确认来源提交与制品的对应关系。本次关闭不授权生产部署。
