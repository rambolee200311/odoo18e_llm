# TV-PRIVATE-SKILL-01 补充验证执行报告

日期：2026-12-10  
本报告保留先前失败记录，仅覆盖已授权的 TV02、TV04 补充任务、TV08 UI 验证及 Composer 分组 UI 调整。业务内容由用户验收；不进行本地业务正确性核对。

## 结论概览

| 项目 | 结论 | 说明 |
|---|---|---|
| TV02（A，Manual） | 任务生成成功；预览通过；下载待用户确认 | 生成 CMR Excel 并显示在 Odoo Thread；OnlyOffice 修正临时主机地址后预览正常。点击下载按钮后，当前 IAB 未提供完成事件，宿主 Downloads 中也未出现新文件，因此不宣称下载已独立确认。 |
| TV04（B，Auto + Manual） | INCOMPLETE | 唯一一次提交后完成 5 次 Responses、13 次 Function 调用；第 6 次请求已开始，但 Runtime 没有完成、失败、超时或中断终态事件，UI 将输入恢复到 Composer，消息未提交。未重试。 |
| TV08（B 同名 Private Skill） | UI 验证通过 | B 能维护自己的 Private `My CMR`，与 A 共享来的同名 Skill 分开显示；B 文档有独立发布历史。未调用 LLM。 |
| Composer 分组 UI | 通过 | 三组顺序、空组隐藏、复选框及四种模式均在真实 UI 中检查。未调用 LLM。 |

## 环境与准备

- 使用本地测试 Odoo `127.0.0.1:8070`、数据库 `odoo18e_llm`，真实 Agent Runtime 和真实 IAB。
- 以获准的测试用户 A、B 分别操作；临时密码未写入报告或证据。
- 订单、原模板及已发布知识用于已授权的真实任务；未修改业务数据、原始模板、既有 Mapping 正文或既有 Skill 正文。
- TV02 OnlyOffice 首次预览失败的根因是本地测试库的 `onlyoffice_connector.doc_server_odoo_url` 仍指向旧 AWS Odoo 地址，远端 Document Server 无法从该地址取本次本地附件。这是测试环境配置不匹配，不是生成文件错误。
- 按此前已授权的开发联调方式临时为本地 Odoo 建立 ngrok HTTPS 通道后，OnlyOffice 预览成功。验证结束后已将配置恢复为原值 `http://172.31.36.66:8069/`，并确认数据库值已恢复；ngrok 会话收到停止信号并已退出。没有把隧道地址留在配置中。

## TV02 — A 用户，Manual

### 任务与结果

- Thread：`30675`；Message：`833`；Run：`ef3b3e2cbfe1458792af628f030db1cd`
- 任务文本：`帮我生成出库订单 OO202611092750 的 CMR。`
- 附件：原始 `CMR_A4_Template.xlsx`
- 使用 GPT-6 Luna；知识模式 Manual，仅手工选择 A 的 `My CMR`；提交一次。
- Agent 生成并在 Odoo 消息中交付 `CMR_OO202611092750.xlsx`。用户任务的业务内容不在本报告中核对。
- OnlyOffice 预览在临时修复 Document Server 回连地址后成功，显示工作表及嵌入二维码；关闭后返回原 Thread。
- 通过 Odoo UI 点击生成附件的 Download 按钮，页面仍留在 Thread。IAB 没有暴露下载完成事件；宿主 Downloads 未观察到本次新增文件。因此下载功能为“已执行 UI 点击、下载落盘未独立证实”，请用户验收。

### 模型、知识及效率

- 8 次 Responses；17 次 Function Calling（15 成功、2 失败）；总耗时 119.575 秒。
- Token：输入 155,876，输出 7,755，缓存输入 126,669。
- Manifest SHA-256：`b7c75edb8c4121a6f42c5ad8e47bb319d72eb76b26c33bc025515334f12786bf`；Knowledge Block SHA-256：`ac03b2baa6da395f6e446c5640fd79fcf0b0501fa85f90b6dfc4e1517a5b07c8`。
- Manifest 选择模式为 Manual；包含 Private CMR Skill（版本记录 ID 921）、Outbound Order Skill（8）、Stock Skill（11），以及 Contact Mapping（1）、Outbound Order Mapping（5）、Project Mapping（2）、Stock Mapping（6）。

| Responses | 耗时 | 输入 / 输出 / 缓存 Token | Function 调用 |
|---:|---:|---:|---|
| 1 | 9.511 秒 | 15,626 / 309 / 0 | `describe_model` ×1 |
| 2 | 7.681 秒 | 16,516 / 263 / 15,609 | `describe_model` ×6 |
| 3 | 13.358 秒 | 17,765 / 571 / 16,513 | `search_records` ×3（2 次失败、1 次成功） |
| 4 | 9.955 秒 | 18,274 / 240 / 17,517 | `search_records` ×2 |
| 5 | 8.105 秒 | 18,999 / 356 / 18,271 | `describe_model` ×1 |
| 6 | 5.924 秒 | 19,666 / 126 / 18,996 | `search_records` ×2 |
| 7 | 7.024 秒 | 20,103 / 167 / 19,663 | `search_records` ×2 |
| 8 | 52.692 秒 | 28,927 / 5,723 / 20,100 | 无 Function；完成最终响应/文件交付 |

### 调用链路分析

- 首轮描述出库订单模型后，第二次 Responses 连续调用 `describe_model` 6 次，查询订单、产品行、托盘组、托盘产品行、仓库和公司元数据；这部分有明确的数据准备目的，但一次 Function 调用对应一个模型，使链路较碎。
- 第 3 次 Responses 两个 `search_records` 因字段错误失败，随后成功查询托盘组；第 4 次重新按可用字段读取订单及产品行，属于模型根据技术反馈纠错。
- 后续继续探索收货人、仓库和公司地址并查询关联记录。输入数据仍通过工具在本地按需读取，没有把完整业务数据集送进模型。
- 主要性能瓶颈为第 8 次 Responses（52.692 秒，占总耗时约 44%，输出 5,723 Token）；本地 Function 执行合计约 275 毫秒，不是主要瓶颈。
- 可考虑的更短链路：优先使用已加载的 Outbound Mapping/Skill 中的模型与关系，首次元数据读取覆盖任务涉及的关联模型，避免相同模型被分散描述；发生字段错误后只修正失败查询。这里是事后分析，不是运行时强制路径。

## TV04 — B 用户，Auto + Manual

### 提交与执行状态

- Thread：`30676`；Message：`835`；Run：`988b1a672dfb4827977827387fb11ad4`
- 使用 GPT-6 Luna、Auto + Manual；手工只选择共享给 B 的 A `My CMR`；附原始模板，任务文本与 TV02 相同；唯一提交一次。
- Manifest SHA-256：`966e889d768feffd7a1302580a70a8a9de46ad8bd4bc44543d30c86d42787b03`；Knowledge Block SHA-256 与 TV02 相同。
- Manifest 包含 A 的 Private CMR Skill（版本记录 ID 921）、Outbound Order Skill（8）、Stock Skill（11），以及 Contact、Outbound Order、Project、Stock Mapping（版本记录 ID 分别为 1、5、2、6）；证明 Auto + Manual 实际解析了选择的 Skill 与关联知识。
- Responses 1–5 共 5 次完成；第 6 次在 `2026-12-10 09:11:05 UTC` 开始，未见完成/失败/超时/中断事件。5 次已完成请求输入 99,224、输出 2,239、缓存输入 83,316 Token，累计模型请求耗时 64.689 秒。13 次 Function Calling 均完成；此外 Responses Trace 中记录了 10 次 Hosted Code Interpreter 调用。第 6 次用量未知，以上是部分合计，不是全 Run 总数。
- UI 中用户输入后来恢复至 Composer；只读 Odoo 查询显示 Message 835 未提交，Thread `30676` 没有消息记录。之后查询 Docker Runtime 日志也仍只有第 6 次请求开始事件，无终态事件。
- 结果：`INCOMPLETE / USER TASK NOT DURABLY SUBMITTED`。不将无终态请求解释为模型、业务权限或文件能力失败；根因没有被日志证实。没有重试，也没有修改产品。

### 链路分析

- 前五次 Responses 中，模型逐步描述出库订单明细、托盘组和产品行，使用 `search_records` 的 sample 模式读取订单及关联数据；实际 Function 执行耗时均为毫秒级。
- 多次 `describe_model` 和样本查询属于模型探索；相比 TV02，TV04 采用 Auto + Manual 并加载相同知识块。完成的请求 Token 增长到第 5 次输入 25,487。
- 第 6 次只证明请求已发出；缺少响应体、Token、函数调用结果及 Runtime 终态，不能评价其后续工具选择或用户任务结果。
- 若重做需先查明该运行挂起的工程原因并经用户授权重新提交。本报告不重试。

## TV08 — B 用户同名 Private Skill

- B 在真实 Knowledge Catalog UI 创建自己的 Private `My CMR`，由 B 作为 Owner；与 A 分享给 B 的同名 Private Skill 是两个独立 Document。
- B 的 Skill 引用了公共 Outbound Order Skill 与 Stock Skill；分别发布 v1、v2，当前 v2，v1 保留历史状态。未将其共享给他人。
- B 的列表 UI 能区分 A 的共享版本和 B 的 Private 版本；B Composer 同时显示自己的 My CMR、共享来的同名 My CMR 和 Public Skills。
- 该项只验证 UI 与版本维护，不调用 LLM。证据：`supplemental/TV08/my-skills-list-b.png`、`supplemental/TV08/private-skill-b-form.png`。

## Composer 分组 UI

已按本次用户要求调整 Composer，仅改动以下三处前端文件：

- `wd_agent/static/src/js/wd_agent_action.js`
- `wd_agent/static/src/xml/wd_agent_action.xml`
- `wd_agent/static/src/scss/wd_agent_action.scss`

按 My / Shared / Public 顺序分组，空分组隐藏；标签只显示 Skill 名称；复选框及多选逻辑不变。A 的真实 UI 中同时勾选本人 Skill 与一个 Public Skill 后，两项均保持选中，并恢复原选中状态。A、B 的真实 Odoo UI 和 Auto / Manual / Auto + Manual / All 四种模式均已检查。UI 检查未点击 Send、不调用 LLM。静态 JS、XML 和 diff 检查通过。没有执行完整模块回归测试，没有提交 Git。

- [分组 UI 验证报告](supplemental/TV08/Composer-Grouping-UI-Report.md)
- [A 用户 Composer 截图](supplemental/TV08/composer-grouping-a-final.png)
- [B 用户三组截图](supplemental/TV08/skills-grouped-ui-both-private.png)

## 原始证据

- [TV02 Runtime 原始日志](supplemental/TV02/runtime-raw.log)：逐次请求输入/输出、Token、Function 名称/参数/结果、运行事件及耗时。
- [TV04 Runtime 原始日志](supplemental/TV04/runtime-raw.log)：包含第 6 次请求启动但没有终态的最后证据。
- [TV02 OnlyOffice 临时配置记录](supplemental/TV02/onlyoffice-temporary-test-config.md)：包括变更前值及恢复结果。
- [TV02 生成后的 Thread](supplemental/TV02/completed-thread.png)
- [TV02 OnlyOffice 预览成功](supplemental/TV02/onlyoffice-preview-after-ngrok.png)
- [TV04 输入恢复、无结果](supplemental/TV04/ui-restored-input-no-result.png)

## 首轮补充报告提交时状态（历史快照）

- TV02：文件生成和 OnlyOffice 预览成功；请用户核对业务内容，并确认下载是否可用。
- 原 TV04 Run：INCOMPLETE，保留未终结记录；当时等待诊断授权。该状态为历史快照，后续唯一一次复验见下方补充执行。
- Composer 分组 UI：技术展示验收通过。
- 未提交 Git；工作区有其他既存改动，本轮没有暂存或提交任何文件。

## TV04 实时时限补充执行（CC Supplement 01）

在接受 TV04 诊断后，本地 Docker Odoo 使用有效 `limit_time_real=1800` 重启并核验。测试用户 B、GPT-6 Luna、Auto + Manual、仅手工选择 A 共享的 `My CMR`、原始模板及原用户任务保持不变；新 Thread 仅提交一次。

本次 Run `742fcb92b83a41e885c823583d609922` 于 87.695 秒完成，9/9 Responses 有终态；15 次 Function Calling 中 1 次 `search_records` 因 `ValueError` 失败；另有 7 次 Hosted Code Interpreter 调用。Token：输入 170,553、输出 2,968、缓存输入 144,203。用户消息成功持久化，但助手表示没有检测到可访问模板，未生成 CMR 文件。OnlyOffice 预览及生成文件下载因无输出文件而 N/A。

将 `limit_time_real` 提高后未重现原 Run 的请求无终态问题，但本次在 120 秒内结束，不能据此证明原中断由旧时限直接导致。Hosted Code Interpreter 工具配置带有 file IDs，HTTPX 文件 API 请求返回 200；日志没有记录文件名映射及 CI stdout，因此模板不可访问的确切环节仍未定位。没有重试。

- [CC 补充契约](supplemental/TV04/CC-Supplement-01.md)
- [IHR 环境实施报告](supplemental/TV04/IHR-CC-Supplement-01.md)
- [ATR 完整执行与链路报告](supplemental/TV04/limit-time-real-1800/ATR-CC-Supplement-01.md)
- [完整 Runtime Trace](supplemental/TV04/limit-time-real-1800/runtime-raw.log)
- [最终 UI 截图](supplemental/TV04/limit-time-real-1800/after-final.jpg)

## TV04 最终状态更新（2026-12-11）

用户接受 Runtime 最小消减后的执行报告，并正式关闭 TV04：**CLOSED — TECHNICAL PASS**。

| 验收项 | 结论 |
|---|---|
| Shared Private Skill 使用 | PASS |
| Knowledge Manifest 与关联知识加载 | PASS |
| Runtime 执行与文件生成 | PASS |
| Odoo UI 文件交付与下载 | PASS |
| CMR 具体业务内容及版面 | 保留用户核验；不阻断本次技术关闭 |

本次成功不单独归因于移除 `max_output_tokens`。重复 Hosted CI 调用及执行耗时仅登记为效率观察项，不形成当前开发需求。此前失败、未完成及对照报告保持原样。本状态更新以 [TV04 Runtime 最小消减后执行报告及关闭判定](../../TV_20261211/TV-PRIVATE-SKILL-01/TV04-runtime-reduction-run-01/TV04-Runtime-Reduction-Execution-Report.md) 和该目录内的原始 Trace、Manifest、UI 证据及生成文件为依据。
