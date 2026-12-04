# RCA-005 — Office 输出与状态门禁

**关联缺陷：** DEF-M4-004  
**状态：** 根因路径已确认；Candidate Accept 子流程未被执行

## Thread 794 调用及实物

两个 `discover` 均返回空 `models`。随后 Agent 调用 `office(action=create)`，不是 M3 `action=export_records`。工具生成并交付文件 `M4TV-20261117-7F2A_Hoymiles_Europe_出库订单与产品明细.xlsx`，SHA-256 `6c3c5973f64ed78ec507f264c079cdd25ff4bacaf360ccb8c9e85c2c7659ca92`。

ORM 版本记录 `office.workbook.version` ID 448 显示：`version_kind=initial`、`state=finalized`、`validation_result=PARTIALLY_VERIFIED`、`delivery_state=delivered`；Session 为 `origin_kind=fileless`，没有源附件，Current 指向该版本。`acceptance_authorization_kind`、Accept 授权消息均为空。文件实物有“出库订单”和“产品明细”两个工作表，仅含标题、列名、项目名及说明“授权检索未返回成功的记录；未填充虚构数据”，没有订单或产品明细数据行。

## 代码与状态机

- M3 Export action 的公开描述规定返回需用户 Accept 的 Candidate：`office_engine/office_engine_m3/models/office_action.py:17-24`。
- M3 system guidance 明确规定 Odoo 记录导出不得调用 `create` / `edit`，而应调用 `export_records`：`office_engine/office_engine_m3/models/llm_thread.py:193-200`。
- M2 同时保留 fileless `create` 的直接 V1 / Current 路径，并明确该旧行为不用于数据导出：`office_engine/office_engine_m2/models/office_mapping_tools.py:1541-1587`。
- M2 `publish_fileless_initial_version()` 允许 fileless initial 版本凭完整文件完整性收据直接推进 Current：`office_engine/office_engine_m2/services/workbook_version_service.py:1628-1658`。

## 根因判断

这不是已证明的 Candidate Accept 内部状态机绕过：M3 `export_records`、Candidate review、Accept 都没有执行。已确认的是 Agent 在模型发现失败后把“从 Odoo 导出数据”路由成了 M2 的 fileless workbook `create`；该 action 按既有 M2 设计直接发布 V1 并 Finalize，因而允许一个无业务记录的说明性工作簿到达用户。

这条兼容路径对空白工作簿是既有行为，但当前系统没有在执行层拒绝 Agent 对数据导出误用该 action。是否需要通用服务端路由门禁应由后续 M4 TV / 设计评审决定；本 RCA 不修改 M2/M3 行为。
