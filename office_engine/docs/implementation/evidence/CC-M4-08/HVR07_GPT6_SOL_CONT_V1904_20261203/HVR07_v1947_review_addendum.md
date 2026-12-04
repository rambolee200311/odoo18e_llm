# HVR-07 v1947 修订验收记录

**日期：** 2026-12-03  
**Odoo Thread：** 5762  
**数据库：** `odoo18e_llm`  
**CC-M4-08：** 保持 CLOSED；本记录只补充 HVR-07 证据。

## 执行范围

按负责人在 Codex 会话中的明确授权，先将 Candidate v1904 接受为 Current，**仅作为后续编辑底稿**；该操作不代表接受最终修订件，也没有执行 Finalize。随后在同一 Thread、使用 GPT-6 Sol（`reasoning_effort=none`）发起修订，要求在保留已有 CMR 内容和模板版式的基础上，将有来源支持的 UN 3480 信息加入 CMR 正文，并生成新 Candidate。没有调用 UI 登录或浏览器操作。

## 生命周期与执行轨迹

- 第一次使用描述性文本触发 Accept 时，现有服务返回 `review_decision_invalid`，`operation_executed=false`，未改变版本状态、未调用 Provider。原始返回保存在 `accept_result_invalid_confirmation.json`。
- 按用户授权的明确决定，在 Odoo Thread 中记录精确决策“接受”，再通过现有 Office Accept 操作成功将 v1904 设为 `accepted_current`。其 `validation_result` 仍为 `PARTIALLY_VERIFIED`，Current 和 Last Valid 均为 v1904。
- 随后 Agent 先检查 Current 状态，再使用 `action=edit` 并明确 `candidate_version_id=1904`。修订请求沿既有 Odoo Thread、Office Tool、Hosted Code Interpreter 和 Candidate 生命周期执行。
- 共 3 次 Agent Provider 请求、3 次响应、0 次 Provider 错误；Agent 总 Token 为输入 173,724、输出 633、缓存输入 60,805、总计 174,357；执行约 79.061 秒。对话中记录 19 次 Tool Call。Hosted Code Interpreter 使用情况按实际工具回执保存在 `agent_run_trace.json`，不与 Agent Token 混算。
- 新 Candidate 为 **v1947**，状态 `partially_verified`，验证等级 `PARTIALLY_VERIFIED`。它没有被 Accept 或 Finalize。Session Current、Last Valid 均仍是 v1904。

## 文件与 SHA

| 项目 | SHA-256 / 状态 |
|---|---|
| v1904 源 Candidate | `4d6b4e973b59ea72d933bc8f31be67650d0dd9aa2c488f8b655d5ad223d1bf55` |
| v1947 Candidate 输出及附件 | `214785f6f886176718583f4d908cabd56500093ced9f452f656641bc47c243ab` |
| v1947 输入 SHA | 与 v1904 源 SHA 完全一致 |
| Odoo 附件 SHA 与 Candidate SHA | 一致 |

## 独立 Oracle 与连续编辑检查

Oracle 通过普通用户 ID 2 的 Odoo ORM 读取 `odoo18e_llm`，未使用 `sudo()`：订单 `OO202611092750`（记录 ID 3298）有 3 条产品行。产品行 ID 6939 的数量为 2，`un_number=3480`，关联产品 `is_dg=true`；该产品的 ADR class、class name 和 packing group 均为空。因此 v1947 只标注了有来源支持的 `UN 3480 | 2 units`，没有推断危险品正式运输名称、类别或包装组。

该订单关联 1 条包装记录（ID 2008），数量 1、尺寸 80 × 120 × 100 cm、记录体积 0.96 m³、毛重 219.5 kg。v1947 的 CMR 体积显示 0.96 m³，与 ORM 记录相符。

逐单元格比较 v1904 与 v1947 的 CMR 工作表：只有 `L27`（在对应货物行增加 UN 3480 和数量）与 `W26`（由跨表公式改为数值 0.96）改变。除这两格外，CMR 工作表的内容、单元格样式、合并区域、列宽、行高及打印布局一致。签名、盖章及实际收货区域保持空白。

**需用户留意的非请求单元格变化：** `W26` 原为 `='Review notes'!G9`，v1947 改为数值 `0.96`。显示值与 ORM 包装体积一致，但公式关系没有保留。本记录将其明确列出供用户决定是否接受；未自行重写 Candidate。

## 版式检查

使用 LibreOffice 将保存的 v1947 XLSX 转为 PDF 并查看渲染页。CMR 表单为 A4 纵向，`fitToPage=true`、宽度 1 页、高度 1 页；PDF 第 1 页为完整 CMR，UN 3480 显示在第 9 栏对应产品行，商品描述未被裁切。其余两页是原 Candidate 中的 Review notes 工作表打印内容，不属于 CMR 表单页数。

## 当前状态与待办

- v1947 的目标业务改动、与 Oracle 的对应关系、附件 SHA 和 CMR 单页版式均已有本记录中的证据。
- v1947 仍是 `PARTIALLY_VERIFIED` Candidate，尚未由用户 Accept；没有 Finalize，也没有最终交付。
- 真实 UI 下载及 UI HVR 仍未执行。候选文件可由用户审阅后决定接受或拒绝；收到决定后再通过既有流程继续。

## 证据文件

- `agent_run_trace.json`：Thread、工具调用、Agent 回复、Candidate 状态、输入输出 SHA、Token 及耗时。
- `provider_sdk_audit.jsonl`：受限 Provider 请求审计。
- `independent_oracle_v1947.json`、`oracle_shell.log`：普通用户 ORM Oracle 及工作簿对比。
- `print_review/Candidate_v1947.pdf`、`print_review/page1.png`：A4 页面渲染证据。
- `odoo_shell_execution.log`、`accept_result_invalid_confirmation.json`：Accept 交互与结果记录。
