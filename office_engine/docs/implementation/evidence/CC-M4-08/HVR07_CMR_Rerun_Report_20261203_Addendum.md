# HVR-07 CMR 复验补充报告 — ACL 修正后真实 Agent 执行

**日期：** 2026-12-03  
**归属：** CC-M4-05 HVR-07；CC-M4-08 已按负责人批准关闭。  
**当前结论：** **PARTIAL — Candidate 已生成并完成独立数据与版式检查；尚未取得用户确认、Accept / Finalize 或真实 UI 下载证据，不能判定 HVR-07 PASS。**  
**执行约束：** 数据库 `odoo18e_llm`，未使用 `sudo()`；未修改 Office Engine 产品代码、Tool Schema、Prompt、验证器或业务任务；未提交 Git。

## 1. ACL 修正及复测前置条件

负责人批准后，在 `addons/worlddepot/security/ir.model.access.csv` 为 `world.depot.outbound.order.pack.product` 添加一条只读 ACL，组为 `stock.group_stock_manager`，权限为 read=1、write/create/unlink=0。通过 Odoo 模块升级安装；WorldDepot manifest 从 18.0.0.1 升到 18.0.0.2。升级日志为 `ACL_UPGRADE_20261203/worlddepot_upgrade.log`。

升级后使用 uid 2 的普通 ORM 权限检查确认：read=True，write/create/unlink=False；查询没有通过 `sudo()` 执行。该 ACL 对该组开放模型记录读取，权限范围与负责人批准一致。

## 2. 执行时间线

| Thread / 模型 | 实际结果 | 证据与说明 |
|---|---|---|
| 5744 / GPT-6 Luna，ACL 修正前 | FAIL：Collector 在读取包装产品关系时收到 ACL AccessError；没有 Candidate。 | 历史细节保留在 `HVR07_CMR_Rerun_Report.md`。本补充不改写该历史结果。 |
| 5760 / GPT-6 Luna，ACL 修正后 | 真实 Agent/Provider 完成探索并创建 Candidate v1900，但候选版式与数据呈现有缺陷。Provider 13 请求/响应，14 次 Agent Tool Call，约 162.334 秒，合计 284,743 Token（input 280,552 / output 4,191；缓存输入 230,258）。 | `HVR07_AFTER_ACL_20261203/`。Candidate v1900 SHA `d8b4de1c2b8ae38cae6402690a3af1101de736b08692eabba02536d2e138f99e`。 |
| 5760 / GPT-6 Luna，修改尝试 | 9 个请求/响应，约 363.075 秒；Provider usage 汇总 input 764,187 / output 1,543 / cached 66,398。Candidate v1901 丢失原订单主要内容；其后两次编辑返回 `provider_candidate_unavailable`。 | `HVR07_AFTER_ACL_20261203/provider_sdk_revision_audit.jsonl`、运行 trace 及 Candidate 文件。该路径未形成可交付修订版。 |
| 5761 / GPT-6 Sol | 初始 Candidate v1902 有收货方、交货地址和产品信息，但体积遗漏，CMR 主页打印时文字被裁切；PDF 总计 3 页（CMR 页加两页补充说明）。Provider 5 请求/响应，14 次 Agent Tool Call，90.779 秒，Agent Token 合计 234,748（input 232,531 / output 2,217；缓存输入 170,664）。 | `HVR07_GPT6_SOL_20261203/`。 |
| 5761 / GPT-6 Sol 编辑 | Agent 查询到包装体积后发起 `action=edit` 并创建 v1903，但附件审计显示该次 Hosted CI 请求 `input_file_ids=[]`；v1903 因而丢失原工作簿已有收货方及产品行。 | `HVR07_GPT6_SOL_20261203/revision_run_manifest.json` 与 Hosted CI 审计。此为该次编辑的实际输入证据；未改代码，后续改用原空白模板重新执行。 |
| 5762 / GPT-6 Sol，干净重跑 | Candidate v1904 已生成，数据与主 CMR 页较前版本改善；仍为 `partially_verified`。Provider 7 请求/响应、17 次 Agent Tool Call、无 Provider 错误，147.774 秒（含 Thread 设置 147.862 秒）；Agent Token input 370,304、output 4,325、cached input 291,824、total 374,629。费用遥测 UNKNOWN。 | `HVR07_GPT6_SOL_FINAL_20261203/`。实际 Provider 展示名为 `OpenAI GPT-5.6 Luna`，请求模型为 `gpt-6-sol`，reasoning effort=`none`。 |

## 3. 最终候选与独立 Oracle 对照

本轮对象是出库订单 `OO202611092750`（ORM id 3298）。独立 Oracle 以 uid 2、非 sudo 读取，记录见 `HVR07_AFTER_ACL_20261203/oracle_result.json` 和 `HVR07_GPT6_SOL_FINAL_20261203/oracle_parties.json`。

| 业务信息 | ORM Oracle | Candidate v1904 | 核对 |
|---|---|---|---|
| 收货方 / 卸货方 | `unload_company` 为 Solarway GmbH，SBR GmbH C/o Solarway，Industriestraße 13b，32694，Dörentrup, Germany | CMR 第 2 栏填写该名称、街道、邮编及城市 | 信息相符；源城市字段本身含 `Germany` 字样，候选按其原值显示。 |
| 交货地点 | `delivery_partner_id` 为 Solarway GmbH，An der Bieke 5，32657 Lemgo，Germany；订单快照亦为该地址 | CMR 第 3 栏填写该地址 | 相符。与第 2 栏是两个不同关系来源及地址，不应合并。 |
| 订单产品 | 3 行：CV030174 数量 2（UN 3480、ADR=true）；CV030208 数量 1；AS020008 数量 1 | CMR 第 9 栏列出 3 种产品及数量；产品名称在连字符处显式换行 | 行数与数量相符，名称可读但含换行，非与源字符串逐字节相同。Candidate 主 CMR 页没有显示 Oracle 已知的 UN 3480；该值仅在 Review notes 中出现，需业务审阅确认其在 CMR 正文中的呈现方式。 |
| 包装 | 1 个包装记录，pack no. 1，pallet；80×120×100 cm；gross weight 219.5 kg；volume 0.96 m³ | 第 7 栏 1、第 8 栏 Pallet、第 11 栏 219.5 kg、第 12 栏公式引用 Review notes 的 0.96 m³ | 数值与来源相符。工作簿保存公式 `='Review notes'!G9`；LibreOffice 打印渲染显示 0.96。Openpyxl 读取的公式缓存为空，因此这里依据公式引用及 PDF 渲染值确认，不声称 XLSX 内含缓存值。 |
| 承运人接货地点/日期 | 无实际交接凭据；仓库地址、计划时间及拣货完成时间均不能证明承运人接管 | CMR 第 4 栏留空，并在 Review notes 说明缺少凭据 | 符合“不确定信息留空并说明”的任务要求。 |
| 发货人/承运人/签收 | 当前记录不能证明合同发货人、实际承运人或实际收货签收 | 相关字段及签章栏留空，Review notes 说明待补充 | 未以 Owner、仓库、计划时间或出库完成时间代替证明。 |

Candidate 中 Customer/Order/Load references 出现在 CMR 第 13 栏“Sender's instructions”。它们没有被标成 CMR 编号，Review notes 也说明这些是引用号；但是否适合放在该栏属于单据业务呈现判断，需用户审核。

## 4. 文件与版式检查

- 原始模板 SHA-256：`11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1`。
- Candidate v1904：`Candidate_v1904.xlsx`，13,477 bytes，SHA-256 `4d6b4e973b59ea72d933bc8f31be67650d0dd9aa2c488f8b655d5ad223d1bf55`。
- Odoo Candidate v1904 附件 id 17553；版本 SHA 与附件 SHA 一致（`attachment_sha_matches_version=true`）。
- CMR 工作表保留 A1:X48 打印区域、A4（paper size 9）、纵向、单页宽高缩放设置及 112 个模板合并区域；与输入模板合并区域集合一致。
- LibreOfficeDev PDF 渲染中，CMR 主工作表为一张 A4 纵向页面；页面截图 `print_review/page1.png` 已进行视觉检查，字段可读，产品名称在格内换行。补充 Review notes 工作表另打印为两张横向页，不属于 CMR 主单页。

## 5. 用户确认与交付状态

Agent 最终消息提供 Odoo 附件链接 `/web/content/17553?download=true`，并明确 Candidate 尚未视为用户确认的正式文件。当前证据没有用户 Accept、Finalize 或实际浏览器下载事件；因此：

- Candidate 创建：PASS。
- Oracle 业务数据核对：PARTIAL/PASS（已核对列明的来源值；第 9 栏 UN 信息呈现及第 13 栏 references 位置仍待用户审阅）。
- A4 CMR 主页布局：PASS（单页、纵向、模板合并结构保留）。
- 用户确认、Accept / Finalize、浏览器真实下载：NOT COMPLETED。
- HVR-07 整体：**PARTIAL / 尚未通过**，不关闭 CC-M4-05 的 HVR 验收。

真实 UI 登录及确认流程未能完成；内置浏览器当前页标题为 `400 | My Website`，URL 为 `/web/login`，DOM 快照调用超时。已将该页交由内置浏览器的 authentication takeover，尚无登录完成证据。临时密码没有留存；Administrator 原密码哈希已恢复并核对相等。未再次尝试代填密码，也未修改认证机制。候选文件已保存在本报告目录中，供直接审阅；不把 Shell Candidate 链接冒充为 UI 下载。

## 6. 证据索引

- 权限复核及安装日志：`HVR07_ACL_Review_20261203.md`、`ACL_UPGRADE_20261203/worlddepot_upgrade.log`。
- ACL 后 Luna 运行：`HVR07_AFTER_ACL_20261203/`，含原始 Provider/Tool trace、Oracle、Candidate。
- Sol 首次执行与编辑：`HVR07_GPT6_SOL_20261203/`，含 Provider 与 Hosted CI 审计、Candidate 1902/1903 和编辑 manifest。
- 最终候选：`HVR07_GPT6_SOL_FINAL_20261203/`，含 `run_manifest.json`、`agent_run_trace.json`、`provider_sdk_audit.jsonl`、模板副本、候选文件、独立 Oracle 及 PDF/PNG 版式证据。
- 前一份 `HVR07_CMR_Rerun_Report.md` 保留 Thread 5744 ACL 修正前 FAIL；本文件是追加复验结果，不覆盖历史结论。
