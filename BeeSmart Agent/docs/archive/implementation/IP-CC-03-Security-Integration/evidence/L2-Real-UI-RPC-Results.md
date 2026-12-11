# IP-CC-03 L2 — 真实 Odoo UI / RPC 验证记录

**日期：** 2026-12-11  
**测试环境：** 本地 Docker Odoo 18 CE / `odoo18e_llm` / `127.0.0.1:8070`  
**执行身份：** Odoo 管理员 UID 2；Agent grant 和数据均为隔离合成测试数据  
**LLM：** 未调用

## Agent 直接模型 List Action

生成测试 Action 1302（Contacts / `res.partner`），仅包含合成联系人、Name 与 City 列。

- 首次打开真实 URL `http://127.0.0.1:8070/odoo/action-1302?debug=1` 后，页面显示 List，pager 为 `1–80 / 81`。
- 点击 Next 后 pager 为 `81–81 / 81`，验证原生分页。
- 在 Name 列过滤合成记录后 pager 为 `1–1 / 1`，只显示该测试记录。
- 点击 City 列后排序指示改变，清除过滤后 Alpha 行排在 Beta 前面。
- 删除持久 Action 的 Agent Context 标识，仅保留 `allowed_company_ids`，以同一 URL 重新打开仍显示 List。此时 Agent 来源由同源 Referer 定位，并继续校验服务端资源关系。
- 在该 Context 已移除的 Action 上提交 `res.partner` Agent Read 撤权后重新打开同一 URL，UI 返回 Odoo RPC 错误；技术详情为 `Agent Object Access denies read on res.partner`。恢复授权后，同一 Action 再次可读取。

截图：

- [Agent List 正常显示及分页](L2-Agent-Action-List-After-Fix.png)
- [Action Context 删除后仍可打开](L2-Agent-Action-Context-Removed-List.png)
- [Context 删除且 Read 撤权后的拒绝](L2-Agent-Action-Context-Removed-Revoked.png)
- [带 Context 的 Agent Read 撤权拒绝历史截图](L2-Agent-Action-Revoked.png)

## 搜索、排序及 Export

搜索和排序使用真实 List UI 操作。对选中合成联系人打开标准 Odoo Export 对话框：

- 首次测试触发 `ir.exports.search_read` 时被过宽的 Context/model mismatch 处理阻断，服务端日志明确显示 `model=ir.exports method=search_read`。原始日志见 [L2-Export-UI-Blocker.log](L2-Export-UI-Blocker.log)。
- 增加仅针对 `ir.exports.search_read` 的原生 UI 元数据通路后，导出对话框正常打开；对话框没有绕过正式导出端点的 Agent 校验。
- Read 允许时，从 UI 选择 XLSX 并点击 Export；请求完成，没有 Odoo 错误，导出对话框按 Odoo 正常流程关闭。截图：[允许状态下导出后 List 页面](L2-Agent-Export-Allowed.png)。本次只验证下载请求执行，不检查导出文件内容。
- 保持已打开的导出窗口，在独立 Odoo Shell 事务中提交 Agent Read 撤权后点击 Export，UI 显示错误；技术详情为 `Agent Object Access denies read on res.partner`。恢复授权后清理测试状态。截图：[撤权后的 Export 拒绝](L2-Agent-Export-Revoked.png)。

## 普通 Odoo 人工访问边界

在 Agent `res.partner` Read 已关闭时，通过数据库现有普通 Contacts Action `base.action_partner_form`（ID 445）打开 `/odoo/action-445?debug=1`。Odoo 原生 Contacts Kanban 正常展示，未进入 Agent Action 拒绝路径，说明 Agent deny 不改变合法普通 Odoo 操作的 ACL/Record Rules 语义。

截图：[Agent deny 下的普通 Odoo Contacts Action](L2-Native-Contacts-Action-Agent-Denied.png)。画面包含原有联系人的界面，因此截图只作为本地验收证据，不在报告中摘录联系人业务内容。

## Workspace 方案 A Dataset List

在 `res.partner` Agent Read 关闭状态下，为用户 2 建立一份仅含 3 行合成值的临时 Dataset、Header、List View 与 Action 1311。源业务模型权限撤销没有阻止已生成快照的 owner 使用其 Dataset，页面显示 `L2-A/B/C` 三行，符合冻结的 Workspace 方案 A。

最初从单独的 Odoo Shell 进程创建 owner group 后，常驻 Web worker 尚未刷新其用户组缓存，第一次 UI 加载提示资源不可用。重启单进程测试服务后，同一已登记 Action 加载成功。该观察属于跨进程组缓存/环境验证证据；冻结契约已明确跨 worker 语义留 IP-CC-04 L4，不转为 CC-03 关闭条件，也未为此扩大产品改动。

截图：[Workspace Dataset List](L2-Workspace-Dataset-List.png)。随后使用现有 TTL 清理机制删除该 Header、3 行和关联视图/Action。

## 关系 Record Rules 与 Web Model 结果

实际 Odoo 18 ORM/Web Model 探针及最终自动化回归见 [Source-Behavior-Probe.md](Source-Behavior-Probe.md) 和 [L1-L2-Final-Component-Tests.log](L1-L2-Final-Component-Tests.log)：

- 根模型 Record Rule 过滤了不可见的联系人。
- 本次 relation Domain 探测未返回隐藏父联系人。
- Odoo 原生 `web_read`、`web_search_read` 的 Many2one 显示名，以及 `web_read_group` 的关联分组值可以包含 Record Rule 隐藏对象信息。
- 当前 Agent RPC 在结果交付前按返回的关联记录 ID 复核 Agent Read 与当前用户 Record Rules，检测到隐藏关联值时拒绝响应。
- 本次 UI 列表本身未把受限关系规则持久化为业务配置；规则泄露及拒绝路径以实测 Web Model 行为和集成测试为准，不把静态字段或 LLM 文字回复作为 PASS 依据。

## 清理与恢复

最终 Shell 新事务核实：本轮 Header/Row/Action/View/Menu 均为 0；`res.partner` Agent Grant 为 0（恢复为原先无 Grant）；合成联系人为 0；数据库 legacy 列默认值和非空属性未变。Odoo 服务保持 Up，`/web/login` 为 HTTP 200，浏览器恢复至 Business API Access Rights 页面。

