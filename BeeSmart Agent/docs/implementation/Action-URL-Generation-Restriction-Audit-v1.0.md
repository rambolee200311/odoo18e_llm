# BeeSmart Agent — Action URL 生成限制专项调查

调查日期：2026-12-20
范围：Agent 指令、Function 契约、Dataset 物化/转换、List View 生成及 Action/记录访问边界。只读调查；本报告未修改这些机制。

## 结论

源码没有禁止把一个 Action ID 和 Record ID 拼成普通 URL 字符串，也没有把该字符串自动执行为 Odoo Action。现有实现有两处容易被模型解释成“不能做”的限制：

1. Runtime 指令把“打开现有 Odoo 业务界面”与“不要接受调用者提供的任意 Action ID”放在同一句中。它的目标是限制 Action 执行/导航，但模型可能将它扩大到用户要求的字符串计算。
2. `transform_result` 的计算列只接受整数和浮点表达式，不能直接增加 `char` URL 列；Runtime 又把它描述为常用 Dataset 计算 Function。模型若选择了该 Function，会遇到真实的 Function 契约限制。

普通 URL 文本列可以通过已有 `execute_local_script` 从当前 Run 的 Dataset 派生：Worker 输出 Schema 支持 `char`，写入阶段接受字符串。生成的 Dataset List View 目前只生成普通 `<field>`，没有配置 URL widget，因此其中 URL 显示为文本，不保证可点击。

CC-02 的固定 Action、模型、domain/context 约束针对服务器创建并交付的 Dataset View 及其执行/访问路径；未发现其禁止在普通字符串字段中计算 URL。用户提供的 Action ID 可以是计算参数，但不是 Action 授权凭证。

## 证据及调用链

### 1. Agent 指令与 Function 契约

`wd_agent/models/agent_runtime.py:115` 当前 Runtime 指令原文：

> When the user explicitly asks to open an existing Odoo business interface, use only an existing trusted Action supplied by the server/current page context; otherwise direct them to the existing Odoo menu. Never create a replacement business Action/View or accept a caller-supplied arbitrary Action ID, domain, or context.

这段文字明确针对“打开现有业务界面”、创建/替换 Action/View，以及把调用者提供的值用作 Action 执行输入。它没有提到将 ID 作为普通文本或数据转换值。自然语言模型仍可能把 “Never … accept a caller-supplied arbitrary Action ID” 过度泛化，这是指令层面的潜在误读，不是服务端禁止字符串生成的证据。

Function 定义（`agent_runtime.py:1014-1063`）：

- `transform_result`：说明支持过滤、追加计算列和排序；`calculations[].type` 仅为 `integer` 或 `float`，表达式仅为 `add/subtract/multiply/divide`。见 `agent_runtime.py:1014-1032`、计算列校验 `1961-1967`。因此不能用此 Function 直接拼接 URL 字符串。
- `execute_local_script`：接受当前任务的 Dataset `result_refs` 和普通 Python `script`；说明隔离 Worker 无业务 ORM/数据库访问，只返回新 Dataset 的引用、Schema、行数及耗时。见 `agent_runtime.py:1035-1041`。
- Local Dataset 的列类型含 `char`。见 `agent_runtime.py:28-35, 996-1006`、`local_script_executor.py:40-47, 272-305`。输出行写入时调用 `_coerce_result_value`；`char` 列要求值为字符串并接受写入，见 `local_script_executor.py:307-329` 与 `agent_runtime.py:1902-1919`。
- `create_dataset_view` 只接受 Dataset 引用、字段和排序，服务端固定结果模型及 domain；Schema 没有 widget/点击行为参数。见 `agent_runtime.py:1050-1063`。

所以，可行的现有链路是：已有完整 Dataset → `execute_local_script` 将每行的 Action ID 与 Record ID 格式化为 `char` 值 → 生成新 Dataset → `create_dataset_view` 展示。若任务没有任何 Dataset，Worker 目前要求至少一个当前任务 Dataset 引用（`local_script_executor.py:54-62`），并非一个无输入的通用 URL 构造 Function。

### 2. Dataset List View 渲染

`view_generator.py:210-235` 使用 `build_result_list_arch()` 创建 View，并给 Dataset 结果绑定 `wd.agent.result.row`、专属 List/Search View、当前 Header domain 和 Action；结果通过 `view_generator.py:265-273` 返回 `/odoo/action-{id}` 链接。

`view_generator_utils.py:79-103` 为 Dataset 每列生成的 XML 只有：

```xml
<field name="char_XX" string="..."/>
```

未设置 `widget="url"` 或其他点击行为。Odoo 18 源码存在标准 `url` 字段 widget（`odoo/addons/web/static/src/views/fields/url/url_field.js:8-54`，支持 `char`），但当前 Dataset View Generator 没有选择该 widget，也没有 URL 专用配置。因此“生成 URL 字符串”有既有路径，“在 Dataset List View 中渲染为可点击链接”尚未由当前生成器实现。

### 3. Action 执行、Dataset 访问与业务记录权限

`agent_action_security.py:19-27, 73-121` 在原生 Action Load、相关 RPC 及 Dataset 访问路径调用服务端检查。`view_generator.py:402-520` 对 BeeSmart Agent 创建的 Action 检查 Header 注册、Owner、Run、TTL、资源登记、View 关联及来源授权；普通 Odoo Action 与 Agent 临时 Action 的判别也在服务端完成。Dataset 的 Action URL 因此不能仅凭一个 ID 绕过已注册资源检查。

业务记录读取仍由 Odoo 当前会话权限、ACL、Record Rules 及 Agent Object Access 约束。URL 字符串本身不读取记录、不取得 Action 权限，也不改变这些服务端检查。把 Action ID 放进字符串不能证明 Action 可访问；点击链接也不能替代授权检查。

已有安全测试 `tests/test_security_integration.py:249-304` 明确验证：助手文本中出现 `https://example.invalid/private` 和 `/odoo/action-999999` 只是文本；没有创建 Action 或 Dataset 资源，`action_url` 为空。Action/Record 的实际访问则由单独的 Action Load、RPC、Dataset owner/TTL 路径验证（同文件约 `1085` 行以后）。

## 四种行为的边界

| 行为 | 当前能力/限制 | 是否属于权限凭证 |
|---|---|---|
| 生成 URL 字符串 | 有 Dataset 输入时，可用 `execute_local_script` 输出 `char` 列；`transform_result` 不支持字符串计算。 | 否 |
| 渲染可点击链接 | 当前 Dataset View 生成器生成普通 `<field>`，未设置 `url` widget；该 widget 在 Odoo Web 客户端存在，但当前生成器未使用。 | 否 |
| 执行 Action | 通过服务端创建/登记的 Agent Action 或 Odoo 原生 Action Load/RPC 路径完成；Agent 临时资源需通过 Owner、Run、TTL、登记等检查。 | Action ID 本身不是 |
| 访问业务记录 | 由 Odoo 当前用户 ACL、Record Rules 及 Agent Object Access 等服务端边界决定。 | Record ID 本身不是 |

## CC-02 限制是否被扩大

CC-02 v0.2 的 SRS 增补（`docs/implementation/CC-02-Workspace-Dataset-Views/SRS-Addendum-CC-02-v0.2.md:9-14`）要求查询结果完整物化到 Dataset、Dataset View 固定结果模型/domain、只读、保留 owner 隔离并不影响原生菜单。TDD 增补（`TDD-Addendum-CC-02-v0.2.md:10-26`）规定固定 `wd.agent.result.row`、Header domain/context、明确绑定只读 Window Action，并维护原生 Action/RPC 保护。

在上述契约中，未找到“禁止把用户给出的 Action ID 当作普通计算参数/字符串”的规则。现有 `_INSTRUCTIONS` 把对“执行/打开 Action 的限制”写成较宽的一般措辞，确有被 LLM 误读的风险；该风险不应被解释为新增服务端授权规则，也不应通过删除服务端 Action 检查来解决。

## 最小处理建议

本轮只调查，未改代码。若用户希望修复拒绝行为，最小方案是：

1. 澄清 Runtime 指令：可将用户提供的 Action ID/Record ID 用作普通字符串或 Dataset 计算输入；这不会执行 Action、证明权限或访问记录。只有实际打开/调用 Action 时才要求受信来源并经过服务端授权。
2. 在现有 Dataset 业务指导中注明：需要拼接非数值列时使用 `execute_local_script` 输出 `char`，而不是 `transform_result` 的 numeric-only `calculations`。
3. 如产品确实要求 Dataset 表格中的 URL 可点击，再单独评估生成器对 `char` 列配置标准 Odoo `url` widget 的最小改动，并验证 URL scheme/目标来源处理；不要把点击行为与 Action 授权合并。

建议回归分别验证：普通文本 URL 拼接成功但未创建/执行 Action；普通 List View 的 URL 是否仍为文本；点击/加载伪造 Agent Action 被现有服务端机制拒绝；合法 Dataset Action 与业务记录继续受 owner/TTL/ACL/Record Rules 约束。

## 调查限制

本次输入未包含用户所指失败任务的 Thread/Run ID、原始请求和拒绝回复，因此不能把上述潜在误读断定为该次失败的唯一因果。源码已确认存在“可被误读的指令措辞”和“Transform 不支持字符串列”两项独立解释；需用对应 Run 的实际 Function Call 序列才能判明该次拒绝走了哪条路径。
