# TV-OFFICE-02 — CMR 多轮生成与编辑总体报告

日期：2026-12-10（Asia/Shanghai）  
总体状态：**三轮均已按要求在同一 Thread 执行，三份 Excel 均已下载保存；多轮文件接续及二维码技术检查完成。用户业务验收待确认。Round 3 打印预览存在货物明细文字偏拥挤/贴近行框的观察项。**

## 1. 执行范围

- 正式版本：`wd_agent 18.0.1.0.18`，AWS Ubuntu 独立 Odoo 测试环境，真实 Odoo Agent UI。
- 三轮使用 GPT-6 Luna、Auto 知识模式，并在同一 Thread `23396` 中依次提交。
- 每轮只提交一次固定任务，无技术提示、无人为修改脚本/工作簿、无用户级重试。
- Round 1 上传原始模板；Round 2 上传 Round 1 的真实下载文件；Round 3 上传 Round 2 的真实下载文件。每个后续 Run 的输入文件 SHA 与前一轮保存文件一致。
- Hosted Code Interpreter 保持可用，符合验证约束。没有强制要求本地 Worker，本轮也未使用本地 Python Worker/Local Data Workspace。
- 没有修改产品代码、Prompt、Mapping、Skill、工具契约或源业务数据。

## 2. 三轮交付

| 轮次 | Thread / Message / Run | Odoo 输出附件 | 本地交付文件 |
|---|---|---|---|
| Round 1 | `23396 / 232 / 7b23a3ae3201497eb8d5e8b051f5f4fa` | `17795` | [Round 1 Excel](round-01/CMR_OO202611092750_Round1.xlsx) |
| Round 2 | `23396 / 234 / 838f0e54cc674b7ab66626daef2a37f0` | `17797` | [Round 2 Excel](round-02/CMR_OO202611092750_Round2.xlsx) |
| Round 3 | `23396 / 236 / a6f772a8cf6943a0af2833930f167bbb` | `17799` | [最终 Excel](round-03/CMR_OO202611092750_Final.xlsx) |

Odoo 下载路径依次为 `/web/content/17795?download=true`、`/web/content/17797?download=true`、`/web/content/17799?download=true`。三份文件均从真实 UI 下载并单独保存。

Round 1 SHA-256：`d0ef1376cdb452e46bbba121a3a2b80bcd688c68439d61279789f5ea35d6aed1`。  
Round 2 SHA-256：`5bb4fdda74d704eaf9a6939328a95115d0ccf42ffc0beb5b52726457fe9070af`。  
Round 3 SHA-256：`2d1431fd1ca966d1fb367db78b452dfabc255bf0bf1b5dbab6f2de5efdff219c`。

## 3. Run 指标汇总

| 指标 | Round 1 | Round 2 | Round 3 | 合计 |
|---|---:|---:|---:|---:|
| Responses | 7 | 4 | 1 | 12 |
| Odoo Function Calling | 9 | 3 | 0 | 12 |
| Hosted Code Interpreter 输出项 | 14 | 3 | 2 | 19 |
| 输入 Token | 94,641 | 101,900 | 18,065 | 214,606 |
| 输出 Token | 6,477 | 1,404 | 2,876 | 10,757 |
| 缓存输入 Token | 61,886 | 74,788 | 0 | 136,674 |
| Responses API 请求耗时合计 | 100.874 s | 36.807 s | 30.316 s | 167.997 s |
| Runtime Run elapsed | 104.465 s | 39.309 s | 32.523 s | 176.297 s |
| Odoo Function 执行耗时 | 36 ms | 7 ms | 0 ms | 43 ms |

实际 API 费用未进入 Runtime Trace，本报告不估算。上表为三个独立 Run 时间合计，不包含用户等待/验收时间及文件下载/打印检查时间。

## 4. 知识加载与上下文

| 轮次 | Auto 选择的当前 Run 知识 |
|---|---|
| Round 1 | `mapping.outbound_order` v1；`skill.outbound_order` v2 |
| Round 2 | `mapping.contact` v1、`mapping.outbound_order` v1、`mapping.stock` v1；`skill.outbound_order` v2、`skill.stock` v2 |
| Round 3 | 当前 Run Manifest 为空；仍在同一 Thread，并附加 Round 2 文件 |

每轮各自的完整 Knowledge Manifest 与正文哈希见各轮 `knowledge-manifest.json`。Round 2 Manifest/Instructions 与 Round 1 不同，但 `knowledge_block_sha256` 却相同；作为诊断哈希口径异常保留，本次未修改 Runtime。Round 3 Manifest 为空仅表示当前 Run 没有新选择的知识，不表示原生 Conversation 无法带入之前的 Thread 消息与附件。

## 5. 链路与效率

- Round 1 由模型探索订单、产品行、包装及联系人模型，调用 9 次 ORM 描述/查询，再用 Hosted Code Interpreter 生成初始文件。工具查询执行总耗时 36 ms；主要耗时在模型请求和托管代码调用。
- Round 2 复用 Thread 中已有订单/仓库上下文，仅描述并查询 Warehouse 与其地址伙伴，3 次 Odoo Function；然后 Hosted Code Interpreter 编辑已上传的 Round 1 文件。比 Round 1 少 3 次 Responses、6 次 Odoo Function；由于本轮知识文档更多且承载同 Thread 历史，输入 Token 高于 Round 1。任务不同，不能把指标变化单独归因于某个设计因素。
- Round 3 没有 Odoo Function，1 次 Responses、2 个 Hosted Code Interpreter 输出项。模型继续处理已附加的 Round 2 文件并生成 QR 与最终附件。
- 三轮 Function Calling 均未出现重复查询重试。模型输出的 Code Interpreter 调用属于 Responses 结果项，不计入 Odoo Function Calling。

## 6. 文件继承、二维码与打印检查

- Round 2 输入文件与 Round 1 输出文件 SHA-256 完全一致；Round 3 输入文件与 Round 2 输出文件 SHA-256 完全一致，表明每轮在真实 UI 上传并沿用上一轮产物。
- Round 2 和 Round 3 工作簿单元格值差异为 0，单元格样式差异为 0，行高和列宽差异为 0；Round 3 新增 1 个 QR 图片。
- QR 解码成功 1 次，payload 为 `SPK-1105105-1`；它与 Round 3 工作簿 `A35` 中的 `Loading Reference: SPK-1105105-1` 完全一致。没有查询 Odoo 对该值做业务真伪核验。
- QR 位于 Instructions 合并区域 `A35:L39`，锚点 `I35`，图像 `348 × 348 px`；打印预览显示其位于可读文本右侧，没有盖住邻栏。
- 工作簿保持模板的 A4 portrait、打印区域 `A1:X48`、fit-to-page `1×1`。LibreOffice PDF 渲染结果一页 A4 portrait。
- PDF 预览显示货物明细区的文字有较紧/贴近表格行框的情况。Round 2 与 Round 3 的单元格值、样式及行列尺寸一致，二维码未改变该区域；此项留给用户判断是否可接受，没有擅自改动。

## 7. 验收边界与状态

- 技术链路：三轮连续提交、上一版 Excel 作为下一轮输入、三版文件通过 Odoo UI 下载，均有 Trace 和文件证据。
- Round 3 QR 解码、与工作簿显示文本匹配、二维码放置和一页 A4 打印属性检查通过。
- 业务数据正确性没有与 Odoo 源记录独立核对，按约定由用户验收。
- 总体验收状态：**技术执行完成，用户验收待定；最终打印可读性观察项待用户判断。**

## 8. 证据位置

- 每轮报告：[`round-01/report.md`](round-01/report.md)、[`round-02/report.md`](round-02/report.md)、[`round-03/report.md`](round-03/report.md)。
- 每轮完整 Runtime Trace、Knowledge Manifest、执行摘要、固定用户任务、文件结构检查和 UI 截图均在对应目录。
- Round 3 QR 与 PDF 验证证据：[`round-03/qr-and-print-check.json`](round-03/qr-and-print-check.json)、[`round-03/qr-decode-result.txt`](round-03/qr-decode-result.txt)、[`round-03/print-preview.png`](round-03/print-preview.png)、[`round-03/print-preview.pdf`](round-03/print-preview.pdf)。
