# My CMR Private Skill 补充验收报告

日期：2026-12-12（Asia/Shanghai）  
验收状态：**技术交付 PASS；业务内容待用户确认**  
环境：本地 Docker Odoo `127.0.0.1:8070`，数据库 `odoo18e_llm`  
用户：测试账号 A，UID 1344（My CMR Skill 所有者）  
模型：GPT-6 Luna

## 1. 任务和交付

按用户批准的权限准备方案，在一次性回归批次中使用原任务文本执行一次：`帮我生成出库订单 OO202611092750 的 CMR。` UI 选择 `Auto + Manual`，仅选中私有 `My CMR` Skill。原始 A4 模板以附件提交。任务完成后返回并保存 `OO202611092750_CMR.xlsx`；输入模板仍作为用户消息附件保留，没有覆盖。

UI 最终回复称已按订单及原模板生成 CMR，使用订单仓库地址、订单保存的送货地址、订单产品及数量，并在 Instructions 栏写入 Loading Reference `SPK-1105105-1` 和对应二维码。承运人、包装详情、毛重、体积、接货日期、签名及盖章等没有资料支持的栏目留空。这里仅记录模型交付说明，未打开或核对工作簿内的业务字段与值；业务正确性由用户验收。

消息附件只读核验：用户消息 1165 附带原模板（Attachment 18173，9,167 bytes，SHA-1 `eef11a4eee69f7c9263dc174eb821e181d745754`）；该文件 SHA-256 为 `11e92c52473685759555ecf8830547ee12e3e18943e2e6cb20a5e2718fd82ed1`，与历史模板一致。助手消息 1166 保存输出文件（Attachment 18174，10,890 bytes，SHA-1 `ae7449b44163ee2579cfb3d78bef4baa2748f6d7`）。真实 UI 显示下载卡片；没有下载或独立检查输出文件内容。

## 2. Run 与知识清单

| 字段 | 值 |
|---|---|
| Thread / Message | `34301` / `1165` |
| Run ID | `b3720b3df1964a35bbe686c193ba404c` |
| Runtime 终态 | `task_completed`，116.830 秒 |
| Knowledge mode | `auto_plus_manual` |
| 显式选择 | `My CMR`，文档 ID `681` |
| Manifest SHA-256 | `f752f33af5817aa246705035546bf0acb343926cd17ac9c6578ab3247d6d7e1c` |
| Knowledge Block SHA-256 | `ac03b2baa6da395f6e446c5640fd79fcf0b0501fa85f90b6dfc4e1517a5b07c8` |

解析的知识资产为 My CMR v2、Contact/Outbound Order/Project/Stock Mapping v1，以及 Outbound Order/Stock Skill v1。没有更改 Mapping、Skill、Prompt 或模型策略。

## 3. 实际调用链路

调用顺序为：`真实 Agent Chat UI → Runtime/知识清单 → GPT-6 Luna Responses → Odoo describe/search Functions 与 Hosted Code Interpreter → CMR XLSX 附件`。

本次共 **8 次 Responses**，总输入 **161,701 tokens**、输出 **7,027 tokens**、缓存输入 **127,304 tokens**（缓存包含在输入中）；Runtime 总时长 **116.830 秒**。共 **16 次 Odoo Functions**（14 次成功、2 次失败）及 **12 次 Hosted Code Interpreter 调用**。逐次时间、模型请求、函数名称与参数、返回计数/错误类型及 CI 调用状态见 [脱敏运行 Trace](evidence/runtime-trace.jsonl)。Trace 不包含完整业务行、模型隐藏推理或模板/工作簿字节。

| 阶段 | 实际动作与结果 |
|---:|---|
| Responses 1–2 | 描述出库订单模型。首次 `search_records` 查询以较宽字段投影读取目标订单时返回 `ValueError`；模型随后去掉 `company_id` 投影并重查，命中 1 个订单。字段错误的底层根因没有单独验证，保留为未决。 |
| Responses 3–4 | Hosted Code Interpreter 检查模板；模型描述仓库、出库产品行、包装信息及包装产品模型。 |
| Responses 4–6 | 查询目标订单的出库产品行 3 条、包装信息 1 条、仓库 1 条及公司 1 条。一次 `res.partner` 搜索以 3 个 ID 被 `AgentObjectAccessError` 拒绝；模型将搜索集合调整为 4 个 ID 后成功返回 4 条。该单次拒绝与预检时权限检查结果不一致，运行时原因未能单凭现有证据确定；它在同一 Run 内被模型调整查询后继续，不代表任务级重试。 |
| Responses 7–8 | 查询订单中的 3 个产品，并通过 Hosted Code Interpreter 继续读取/填充模板并生成交付文件。Runtime 以 `task_completed` 结束，UI 显示 CMR 下载卡片。 |

## 4. 调用链路分析

- 首个订单查询的宽字段投影失败，模型去掉 `company_id` 后查询成功；由于没有单独对比和复现失败字段，不能断言它是唯一错误原因。
- `res.partner` 首次读取被 Agent Object Access 拒绝，增加公司 Partner ID 后相同模型读取成功。业务数据 ACL/Record Rules 和 Agent Read 曾通过独立只读预检；本 Run 内拒绝的具体授权上下文或模型查询原因不明。未再次提交用户任务，也未改变运行时授权。
- 7 次模型描述与 9 次数据搜索用于确定 CMR 所需的订单、公司、仓库、联系人、产品和包装信息。12 次 Hosted Code Interpreter 调用覆盖模板读取/处理和文件生成；链路最终交付成功，但比“已知字段与模板”的理想链路更长。真实系统仍由模型自主决定工具顺序，未通过本次验收增设固定执行路径。
- 未验证业务值、未执行额外数据 Oracle 或第二次任务运行。没有增加或撤销权限，也没有修改产品代码或知识资产。

## 5. 验收判定

- **技术交付：PASS。** 真实 UI 提交、GPT-6 Luna Runtime、My CMR 私有 Skill、Odoo 数据 Functions、Hosted Code Interpreter 及 XLSX 下载附件均有可追溯证据。
- **Security：本任务未覆盖新安全 TV。** 复用用户已确认通过的 Object Access TV 和 Business API TV 证据，不重复运行。
- **业务验收：PENDING。** 用户尚未核对 CMR 表格内容、地址、产品数量、引用号及二维码位置。
- 本次任务只运行一次。保留了两次 Function 错误及同一 Run 内的自主纠错证据。
