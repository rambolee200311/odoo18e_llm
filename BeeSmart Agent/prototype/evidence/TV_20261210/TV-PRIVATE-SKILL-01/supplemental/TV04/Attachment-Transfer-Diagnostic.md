# TV04 Excel 附件传递链路诊断

日期：2026-12-10  
范围：仅检查已保存的 TV02 成功 Run、TV04 本次 `limit_time_real=1800` Run、Odoo 测试库附件元数据、当前 Runtime 源码和已有 Trace。不调用模型、不重提任务、不修改产品代码或知识资产。

## 1. 结论摘要

- 两轮 Odoo 消息都附有同一份 `CMR_A4_Template.xlsx`：文件大小均为 9,167 bytes，SHA-1 均为 `eef11a4eee69f7c9263dc174eb821e181d745754`。TV02 对应 Odoo attachment ID **17827**；TV04 对应 ID **17840**。
- 两轮均各有一次 OpenAI `POST /v1/files` 返回 HTTP 200；任务结束时均有对应的 `DELETE /v1/files/{file_id}` 返回 HTTP 200。由删除端点记录确认的 OpenAI file_id 分别是 TV02 **`file-61kHCU4RtRNHTje1fTrPXw`**、TV04 **`file-8TN2yoseWbvW7u2LiSLdmi`**。
- 两次 Responses 请求中 Hosted Code Interpreter 工具配置均包含 `container.file_ids` 字段。Runtime 的上传结果被加入本次 `dataset_ids`，随后传给每一次 Responses 调用；源代码链路、单次文件上传成功记录和任务结束时按对应 file_id 删除的记录相互吻合。因此，现有证据高度支持 TV04 的上传文件 ID 已提交给 Hosted CI。
- TV02 Trace 进一步证明 CI 曾通过 `/mnt/data/file-61kHCU4RtRNHTje1fTrPXw-CMR_A4_Template.xlsx` 打开模板并加载工作簿；之后生成的 Excel 通过容器文件内容端点成功取回。
- TV04 的 CI 目录检查调用均显示 `completed`，但 Trace 没保存这些调用的 stdout/返回值。Trace 也没有记录 TV04 对模板执行 `openpyxl.load_workbook`、`pandas.read_excel` 或直接 `open()`。因此无法证明 TV04 的 `/mnt/data` 当时实际列出了什么，也无法区分“CI 挂载目录没有模板”和“模型未据检查结果继续读取模板”。

**归类：现有证据不足以认定附件传递的工程缺陷。可确认的任务执行事实是：模型在 TV04 未进入模板读取/工作簿解析步骤，最后报告模板不可访问。造成该判断的直接根因尚不能定案，因为目录检查结果没有保存在 Trace 中。**

## 2. 附件和 OpenAI file_id

| Run | Odoo Message / Attachment | Odoo 文件元数据 | OpenAI 文件上传及清理记录 |
|---|---|---|---|
| TV02 成功 | Message 833；Attachment **17827** | `CMR_A4_Template.xlsx`；9,167 bytes；SHA-1 `eef11a4eee69f7c9263dc174eb821e181d745754` | `POST /v1/files` 200；file_id **`file-61kHCU4RtRNHTje1fTrPXw`** 的清理请求 `DELETE /v1/files/{id}` 200 |
| TV04 失败（1800 秒配置） | Message 836；Attachment **17840** | `CMR_A4_Template.xlsx`；9,167 bytes；SHA-1 `eef11a4eee69f7c9263dc174eb821e181d745754` | `POST /v1/files` 200；file_id **`file-8TN2yoseWbvW7u2LiSLdmi`** 的清理请求 `DELETE /v1/files/{id}` 200 |

Odoo 数据库中的两份附件分别关联各自的 `wd.agent.message`，类型为 XLSX，`datas` 存在且解码后内容长度为 9,167 bytes。两份附件校验值相同，确认两轮上传的是同一模板内容。

### file_id 证据边界

Runtime 诊断日志在序列化 Responses 请求时会对键名包含 `fileid` 的值做脱敏，因此 `container.file_ids` 在原始 Runtime Trace 中显示为 `[REDACTED]`，无法从该字段直接复制其原始数组。两轮的 OpenAI `POST /v1/files` 成功时间均早于首次 Responses 请求；各 Run 的结束清理 URL 记录了具体 file_id。结合 Runtime 代码将 `_upload_attachment()` 返回值加入 `dataset_ids`，再把它放进 Hosted CI 的 `container.file_ids`，能够确认附件上传及 CI 配置路径；但无法逐字复原脱敏后的每次请求 JSON。

## 3. 是否传入 Hosted Code Interpreter

当前 Runtime 的实际流程为：

1. 从用户消息附件（以及需要时 Thread 最近的 XLSX）读取附件。
2. `_upload_attachment()` 检查当前用户读取权限，读取 Odoo 附件二进制并调用 `client.files.create(..., purpose="user_data")`，返回 OpenAI `uploaded.id`。
3. 返回的 ID 同时加入 `uploaded_ids` 和 `dataset_ids`。
4. `_stream_response()` 收到 `dataset_ids`；当存在 CI 工具时，将去重后的 ID 放入 `code_interpreter.container.file_ids`。

对应代码位置：

- [agent_runtime.py:305](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:305>)：上传每个输入附件并将返回 ID 加入列表。
- [agent_runtime.py:330](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:330>)：把 `dataset_ids` 传入每次 Responses 请求。
- [agent_runtime.py:477](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:477>)：构造 Hosted CI 工具配置。
- [agent_runtime.py:479](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:479>)：把文件 IDs 放入 `container.file_ids`。
- [agent_runtime.py:1671](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:1671>)：收集本轮及最近的 Excel 附件。
- [agent_runtime.py:1684](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:1684>)：检查权限并上传 Odoo 附件。

两轮每个 `responses_request_started` Trace 都包含 Code Interpreter 工具配置及脱敏后的 `container.file_ids` 字段。结合每轮恰好一次成功文件上传、对应 ID 的成功清理请求及上述调用链，可判定文件 ID 已被纳入 Hosted CI 请求配置；日志脱敏使其不能独立展示具体请求字段值。

附件并非以 Responses `input_file` 项提交。两轮请求输入类型中没有 `input_file`；附件走的是 Hosted CI 容器 `file_ids` 挂载路径。此行为与当前实现相符。

## 4. Hosted CI 目录检查及文件读取结果

### TV04 失败 Run

Trace 中有 7 次 Hosted CI 调用，均记录 `status="completed"`：Request 3 六次，Request 6 一次。

- Request 3 包含 `os.listdir('/mnt/data')`，并尝试读取 Hosted CI 内置 Spreadsheet Skill 文件及列出其目录。
- Request 6 执行 `print(os.listdir('/mnt/data'))` 和递归 `glob` 检查。
- Trace 没保存这些 CI 调用的 stdout 或返回值，故不能确认目录清单中是否出现 `CMR_A4_Template.xlsx`。
- 所有 CI 调用的代码记录中，没有打开模板路径、调用 `openpyxl.load_workbook()` 或其他工作簿解析操作。
- Request 9 模型最终回复“没有检测到可访问的 Excel 模板”；Thread UI 同时显示用户消息确实带有 `CMR_A4_Template.xlsx`。
- 本轮没有生成 CMR 文件，因此没有容器生成文件的内容下载请求。

`status="completed"` 仅说明 CI 调用执行完毕，不代表目录输出中存在或不存在模板。当前证据不包含该判定所需的 stdout。

### TV02 成功 Run

- Request 3 的 CI 脚本打印 `/mnt/data` 清单。
- 后续 Request 8 的 CI 脚本明确使用路径 `/mnt/data/file-61kHCU4RtRNHTje1fTrPXw-CMR_A4_Template.xlsx`，调用 `openpyxl.load_workbook()` 并检查工作表及模板结构。
- 模型随后生成 `/mnt/data/CMR_OO202611092750.xlsx`。
- Trace 记录 `GET /v1/containers/.../files/.../content` 返回 HTTP 200，助手消息以 `CMR_OO202611092750.xlsx` 引用输出文件。

因此 TV02 有模板在 Hosted CI 中可见并被实际读取的直接证据；TV04 只有目录扫描代码及完成状态，没有目录返回值或模板打开证据。

## 5. 两轮链路比较

| 环节 | TV02 | TV04（本次失败） |
|---|---|---|
| Odoo 附件 | ID 17827；名称、大小、校验值正确 | ID 17840；与 TV02 同内容 |
| OpenAI 文件上传 | POST 200；file_id `file-61kHCU4RtRNHTje1fTrPXw` | POST 200；file_id `file-8TN2yoseWbvW7u2LiSLdmi` |
| Hosted CI 请求配置 | 有 `container.file_ids`（Trace 脱敏）；代码路径将上传 ID 传入 | 有 `container.file_ids`（Trace 脱敏）；代码路径将上传 ID 传入 |
| CI 文件发现/读取 | 有读取模板的显式路径及 `openpyxl.load_workbook()` 调用 | 有两轮目录扫描，但没有工作簿读取调用；目录输出未保存 |
| 文件交付 | 输出文件内容端点 GET 200，生成文件交付 | 无输出工作簿，无文件内容下载请求 |

源端 Odoo 附件、OpenAI 上传 API 及 Runtime 到 Hosted CI 的配置链路，在两轮证据中没有可见差异。可见差异发生在 CI 任务代码：TV02 使用文件路径实际加载工作簿；TV04 只检查目录后结束任务。

## 6. 诊断分类

### 未发现可复现的附件传递工程缺陷

TV04 的 Odoo 附件存在且内容正确；OpenAI 文件上传返回成功；Runtime 按代码将上传 ID 提交到 Hosted CI 配置；调用正常完成。这些证据不支持“Runtime 没上传附件”或“Runtime 未把文件 ID 放进 CI 请求”的判断。

### 已确认模型未完成模板读取

TV04 模型调用了目录检查，但没有在已记录的 CI 代码中打开模板或解析工作簿，最终报告模板不可访问。故任务失败点位于“发现模板后继续读取并加工”的步骤之前。

### 根因仍有一处证据缺口

Trace 未保留 TV04 目录检查的 stdout，也没有逐请求原始 `container.file_ids` 值（该字段被运行日志脱敏）。因此无法判断 CI 当时是否实际看到了模板，也无法证明模型是误判目录结果，还是平台挂载未呈现文件。综合结论为：**任务层面确认模型未执行模板读取；上传/传递工程缺陷未证实；“为何模型认定文件不存在”的根因证据不足。**

## 7. 查阅的证据

- Odoo 测试库只读查询：TV02 Message 833 / Attachment 17827；TV04 Message 836 / Attachment 17840；仅输出名称、大小、checksum 及元数据，未输出文件正文；查询后执行事务回滚。
- [TV02 Runtime Trace](../TV02/runtime-raw.log)
- [TV04 Runtime Trace](limit-time-real-1800/runtime-raw.log)
- [TV04 最终 UI 快照](limit-time-real-1800/ui-final.txt)
- [TV04 执行报告](limit-time-real-1800/ATR-CC-Supplement-01.md)
- 当前 Runtime 源码及日志脱敏实现；未修改。

本报告仅归档诊断结果，不提出或实施 CC Supplement 02。
