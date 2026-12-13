# IP-CC-04 环境恢复与权限矩阵证据

日期：2026-12-12（Asia/Shanghai）  
范围：AWS 非生产 Odoo 8091/8069、macOS Docker Odoo 8070、本地测试用户权限。  
安全：不含密码、API Key、数据库口令或私钥。

## AWS 8091

- 目标：3.79.7.8 非生产 Odoo，监听 127.0.0.1:8091，数据库 odoo18e_llm。
- 独立环境：/home/ubuntu/beesmart-cc03/venv-18.0.1.0.33。
- 进程：PID 237128，启动时间 2026-12-12 08:05:08（服务器时间），解释器位于独立 venv。
- HTTP：curl http://127.0.0.1:8091/web/login 返回 200。
- 数据库模块：wd_agent installed 18.0.1.0.33；wd_agent_api_test installed 18.0.1.0.2。
- pip check：No broken requirements found.
- 依赖核查版本：openai 2.54.0；PyJWT 2.15.1；anyio 4.14.2；pydantic 2.13.4；httpx 0.29.0；idna 3.20；mcp 2.3.0；emoji 2.16.0；markdown2 2.5.5；jsonschema 4.26.0；PyYAML 6.0.3。

## 8069 只读共享环境审计

- PID 181611，启动时间仍为 2026-12-09；/web/login 返回 200。
- 未重启、未降级、未更改 8069 或共享 venv。
- 当前共享 venv 包：openai 2.54.0；anyio 4.16.0；pydantic 2.14.4；httpx 0.29.0；idna 2.10；PyJWT/mcp/emoji/markdown2/jsonschema/PyYAML 未安装。
- pip check 输出：autobahn 26.11.2 要求 cryptography>=50，但当前 3.4.8；service-identity 26.1.0 要求 cryptography>=47，但当前 3.4.8。
- 这些冲突的实际运行影响没有在 8069 上验证。服务 HTTP 200 仅证明可连接。先前 shared venv 的 openai 安装及之后记录的包状态已在环境报告中保留；对当前差异逐包的因果来源没有充分证据。

## 本地 Docker 权限矩阵

数据库 odoo18e_llm；模块 wd_agent 18.0.1.0.33；用户组及 Agent grants 写入时间 2026-12-12 07:10:26.583660。容器 bee-smart-ipcc03-l2-odoo-1 新启动时间 2026-12-12T07:10:46.462044508Z，晚于权限提交。重启后本地只读 Odoo Shell 得到：

| 用户 | 模型 | Odoo Read ACL/Record Rules | 可见记录计数 | Agent Read 检查 |
|---|---|---:|---:|---|
| tv-private-skill-a UID 1344 | world.depot.inbound.order | Allow | 1675 | Allow |
| tv-private-skill-a UID 1344 | world.depot.inbound.order.product | Allow | 6286 | Allow |
| tv-private-skill-a UID 1344 | world.depot.inbound.order.products.pallet | Allow | 7229 | Allow |
| tv-private-skill-a UID 1344 | world.depot.inbound.order.summary | Allow | 5690 | Allow |
| tv-private-skill-a UID 1344 | product.product | Allow | 3205 | Allow |
| tv-private-skill-b UID 1345 | world.depot.inbound.order | Deny | — | odoo_model_access_denied |
| tv-private-skill-b UID 1345 | world.depot.inbound.order.product | Deny | — | odoo_model_access_denied |
| tv-private-skill-b UID 1345 | world.depot.inbound.order.products.pallet | Deny | — | odoo_model_access_denied |
| tv-private-skill-b UID 1345 | world.depot.inbound.order.summary | Deny | — | odoo_model_access_denied |
| tv-private-skill-b UID 1345 | product.product | Allow | 3205 | Allow |

TV01/02 fixture changes: A received groups 4/44/61; B had VAS User group 101 removed. Agent Object Read enabled for four inbound models and product.product; all write/create/unlink flags are false. Original membership state was recorded before change in Environment-and-Fixture-Report.md. These rows/groups remain temporary until CC-04 finish and must then be restored.

Read Record Rules found on inbound order: rule 386 for administrator/project/user groups with domain False; rule 400 applies only to OFOUNDATION; portal rule 431 applies only to Portal. The summary model has administrator rule 383 with domain False and OFOUNDATION rule 396. No matching Read rules were found for the two inbound detail models or product.product. A belongs to applicable administrator groups; B does not. B's request is denied by model ACL before a Record Rule can return a filtered result.

## AWS ACL and Agent authorization

Users cc04-tv-a-20261212 UID 1342 and cc04-tv-b-20261212 UID 1343 have Agent Read grants for the same five models. A's Odoo Read/Record Rule result counts are 1675, 6286, 7229, 5690 and 3205 respectively, and Agent checks allow all. B's Odoo ACL denies the four inbound models and allows product.product; Agent combined checks deny the four inbound models with AgentObjectAccessError (error category odoo_model_access_denied) and allow product.product. Applicable inbound-order and summary Administrator Record Rules have domain False; no matching detail-model Read rules were found.

## 本地 Docker UI 接入情况

- Compose 状态：Odoo container Up，127.0.0.1:8070 到容器 8069。
- 本地 HTTP /web/login：200。
- open_in_codex 打开 URL 请求排队，Codex 主窗口导航到当前 Thread；随后调用 Browser 插件仍返回 Local browser access is unavailable for this chat，没有可读取的 IAB tab。
- 因此没有登录页面快照、UI 输入或点击，也没有新 Runtime Message/Run。真实 UI 验收必须等 IAB 接入后完成。
