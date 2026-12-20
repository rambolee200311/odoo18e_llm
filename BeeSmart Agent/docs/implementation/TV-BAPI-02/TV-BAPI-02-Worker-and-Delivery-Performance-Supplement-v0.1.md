# TV-BAPI-02 — Worker 与结果交付性能补充报告

**测试环境**：Ubuntu `3.79.7.8:8091`，`odoo18e_llm`；代码版本 `wd_agent 18.0.1.0.57`、`stock_barcode_lite 18.0.1.2.2`。测试使用 Odoo ORM 与运行时，不使用直接 SQL，不创建新环境。

## Local Python Worker

通过实际拥有 Dataset 的管理员 Run 调用 Worker，统计完整 Dataset 读取、分页数和 ORM 读取调用：

| Dataset 行数 | 读取结果 | 页数 | ORM 调用 | Worker 耗时 |
|---:|---|---:|---:|---:|
| 519 | 完整读取并生成 1 行汇总 | 2 | 5 | 1.525 秒 |
| 673 | 完整读取 | 2 | 5 | 1.477 秒 |
| 15,661 | 完整读取 | 32 | 35 | 11.391 秒 |

此前非 Owner 身份的 519 行探测被权限拒绝，随后以 Dataset Owner 身份执行成功。该行为符合 Owner 边界；没有通过 sudo 绕过。正式 TV Run 中也保留 Worker 首次失败及重试记录：TV03 多次失败后成功；TV04B 一次失败后成功；TV04D 三次失败后成功；TV05 六次失败后成功；TV08A 两次失败后成功。TV07、TV08B/C 未记录 Worker 失败。

## Dataset 与二次计算规模

- API01 单日历史快照：673 行；API03 同日库龄：673 行。
- API02 单日 Dataset：519 行的专门 Worker 用例完整读取；月度 Dataset：15,661 行，TV Run 与 Worker 均完整处理。
- 多 Dataset 协同 TV03/TV05/TV07/TV08 按产品和位置粒度执行本地 join、聚合及核对。业务明细仅留在 Local Data Workspace；LLM 侧使用 Dataset 引用、结构/计数和摘要。

## Excel 交付核验

通过 Odoo ORM 读取并在本地内存检查 16 个 Run 附件的 ZIP 完整性、Workbook XML、Worksheet 名称及行数；所有 16 个 `.xlsx` 均可解析，没有损坏的 ZIP/Workbook。检查只记录结构及计数，没有输出工作表业务单元格。

- TV04B 月度明细工作表 15,662 行（含表头）。
- TV04D 月度货位工作表 11,605 行（含表头）。
- TV05 产品/货位日明细工作表 1,801 行（含表头）。
- TV05、TV07 生成单一汇总工作簿；TV08 运行产生同名不同尺寸附件或拆分工作簿，交付结构有差异，见 TV08 报告。

工作簿结构校验不等于逐单元格业务值独立复算；TV08 的跨 Run 文件内容一致性仍未验证。

## Dataset View 浏览器时延及 API 撤权

在授权的临时访问检查中，8091 的本机 Odoo `/web/login` 返回 HTTP 200，服务器内请求耗时约 0.036 秒。临时 SSH 本地转发只对运行隧道的本机 namespace 有效，用户浏览器无法访问其 `127.0.0.1`。经用户批准短暂启动 ngrok 后，隧道请求拿到登录页 303，但当前 Codex in-app browser 对该临时域名报连接关闭，未能打开已认证 Dataset View 页面。因此**页面实际渲染耗时、筛选交互及用户端加载性能未测得**。隧道及 SSH 转发随后已关闭，未继续暴露服务。

复用 TV06A 及现有 Dataset 记录验证：API03 正常启用时，直接 API Dataset（673 行）和其派生的年龄汇总 Dataset（4 行）在管理员关闭 `stock.inventory_age` 后，新的来源授权复核均被拒绝；恢复启用后 Registry 为 `registered` 且 API enabled。Skill 始终保持 Published。此处验证 Business API 禁用及派生 Dataset 来源授权，不声称重新覆盖所有用户组、Capability 或 Odoo 原生 ACL 撤权路径。

## 性能结论

完整分页 Worker 对 15,661 行 Dataset 的实测约 11.4 秒；Dataset View 的浏览器级时延仍是明确未验证项。正式 TV 执行中存在 Worker / Export 重试，虽最终 Run 成功，错误及重试均保留。后续应单独安排可达的已认证浏览器环境，验证 List View 页面加载并对 TV08 工作簿逐值抽样/复算；本次不据此新增代码或扩展性能整改范围。
