# Action URL 与 Dataset List View 实施报告 v0.1

## 范围与结果

按已评审方案完成 Dataset 中受控字符串计算与 URL 列支持。URL 仍是普通数据值；生成、保存或点击 URL 不授予 Action 或业务记录权限。没有实现 Agent 自动发现 Odoo Base URL 或业务 Action ID；源码调查和真实任务已确认这是当前版本的独立缺口，扩展方案见下文，尚未实施。

## 实施内容

- `wd_agent/models/agent_runtime.py`：运行指令区分 URL 数据生成与 Action 执行；`search_records` 和 `transform_result` Schema 接受 URL 类型；`transform_result` 增加受控 `concat`、简单命名占位符 `format`。操作数只允许标量字面量或前序 Dataset 列，禁止任意表达式、Python、属性/索引访问。计算 Char 上限 4096，URL 上限 2048；URL 仅接受 HTTP(S) 或单斜杠根相对路径，并拒绝不安全协议、协议相对 URL、凭证、空白、反斜杠及控制字符。
- `wd_agent/models/local_script_executor.py`：Worker Schema 将 URL 映射到既有 Char 槽，并复用服务端值校验。
- `wd_agent/models/view_generator_utils.py`：逻辑类型为 URL 的 Dataset 列生成 Odoo 标准 `widget="url"`；普通 Char 不添加 URL widget。
- `wd_agent/tests/test_result_string_and_url.py`：覆盖字面 Action/Record ID、列引用、URL 校验、边界长度、Widget 选择及 Worker Schema。

未新增 Function、业务模型、数据库字段、任意表达式引擎或业务 Action；未改动 ACL、Object Access、Dataset Owner/Run/TTL、公司范围或 Record Rules。

## Base URL / Action 元数据发现调查

当前 Agent Function 契约不提供这些元数据：

- `_tool_definitions()` 暴露 `discover_models`、`describe_model`、`search_records`、`transform_result` 等工具；没有 Base URL 或 `ir.actions.act_window` 查询工具。
- `_discover_models()` 返回当前用户可读的模型名与标签，不返回 Action。
- `_describe_model()` 返回字段与关系元数据，不返回实例地址或 Action。
- `search_records` 使用当前用户权限读取业务记录，没有读取 Action 元数据的路径。
- `agent_runtime.py` 中的 `base_url` 是 `wd_agent.openai_base_url` Provider 配置，不是 Odoo 实例地址；不能将其用于业务链接。
- `view_generator` 创建 Dataset 自身的 Agent List View Action，不等于发现目标业务模型已有的业务 Action。

因此，用户不提供 URL 参数时，Agent 当前无法可靠推导 `{base_url}` 和目标业务 Action ID。TV01/TV03 中出现的 `/web#id=...&model=...` 是通用记录哈希 URL，并非按要求查得的业务 Action URL。

### 最小后续扩展建议（待批准，未实施）

复用现有 `describe_model` 响应或当前 Runtime 的受信任服务器上下文，增加只读、服务端计算的实例公开 Origin 和该业务模型一个现存、可用的可信 `ir.actions.act_window` ID。Action 选择应由 Odoo 服务端元数据解析并受现有页面/模型访问约束；不提供任意 Action 搜索/执行 Function，不允许 LLM 自选或创建 Action。Agent 再用既有 `transform_result` 生成链接文本。记录读取仍由当前用户 ACL、Record Rules、Object Access 和现有授权检查决定。此建议需单独确认后再实施。

## 验证状态

- 定向 Odoo TransactionCase：8 项通过，`0 failed, 0 error(s)`；日志见 `/private/tmp/action-url-l1-final.log`。
- 真实 UI：TV01 的链接在当前 Odoo 主机上可点击并打开正确出库订单；Agent 输出仍未满足绝对 URL 与目标 Action ID 验收条件。TV02 Worker 故障，TV03 只部分完成。逐项证据见 [真实任务验收报告](Real-Agent-Task-Acceptance-Report-v0.1.md)。

## 结论

已交付的是安全的字符串 URL 生成、Dataset 存储和原生链接渲染能力。Agent 自主发现当前实例域名及业务 Action 的能力未交付，不能据此宣称完整 URL 自动生成验收通过。
