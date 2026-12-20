# Action URL 与 Dataset 字符串计算 — 最小技术方案

状态：Frozen，获准实施  
日期：2026-12-20  
依据：[Action URL 生成限制专项调查](../../implementation/Action-URL-Generation-Restriction-Audit-v1.0.md)

## 1. 范围与目标

解决 Agent 将 Action ID、Record ID 作为数据参与计算时的指令歧义和 Dataset 表格 URL 不可点击问题：

- 明确“生成/保存/展示 URL 数据”不等于执行 Action、授予访问权或读取记录。
- 在现有 `transform_result` 内增加受控字符串计算，直接读取和写入 Local Data Workspace，不调用 Local Python Worker。
- 增加 URL 逻辑列，复用现有 Char 槽位存储，由服务器生成的 Dataset List View 自动使用 Odoo 标准 `url` widget。
- 不改变 Dataset-only、只读 Dataset、Owner/Run/TTL/公司范围、资源登记、ACL、Record Rules 或 Object Access 检查。

## 2. 当前实现及修改点

1. Runtime 指令在 `wd_agent/models/agent_runtime.py` 的 `_INSTRUCTIONS` 中将可信 Action 要求与“caller-supplied arbitrary Action ID”写在一起，可能让模型误以为 ID 不能作为计算数据。
2. `transform_result` 的 Function Schema 和 `_prepare_calculation_columns()` 目前仅接受 `integer`/`float`，表达式只支持有限四则运算；计算实现集中在 `_validate_expression()`、`_evaluate_expression()`。
3. Dataset 类型到物理槽位的映射位于 `_RESULT_SLOT_PREFIX`；持久化行模型已有 `char_01`…Char 槽位，因此 URL 不需要新增数据库列或模型。
4. `view_generator_utils.build_result_list_arch()` 当前生成普通 `<field>`；`view_generator.py` 从 Header 中读取逻辑 Schema 后统一生成 List View。Odoo Web 已有支持 Char 的标准 `url` widget。
5. Local Worker 有独立输出 Schema 校验，新增 URL 类型时需保持 Worker 输入/输出 Schema 的类型闭合，但字符串计算本身由 `transform_result` 完成。

## 3. 最小实现方案

### 3.1 Runtime 指令

在原 `_INSTRUCTIONS` 中重写 Action 边界说明，建议语义如下：

> Action ID 和 Record ID 可以按用户要求作为普通值参与字符串、Dataset 和 URL 计算，并可将结果保存在或显示于 Dataset。生成或展示 URL 不会执行 Action、证明访问授权或读取其指向的记录。只有实际打开/调用 Action 时，才使用服务端提供且通过现有服务端检查的 Action；任何记录读取继续使用当前用户权限。不得因用户提供的 ID 而创建、执行或授权 Action。

保持现有“不得创建替代 Action/View”“不得接受任意 Action/domain/context 作为执行输入”的要求，只收窄其语境到 Action 执行/导航，不放宽任何服务端检查。

### 3.2 受控字符串计算

保留 `transform_result` 的参数入口、授权、Run 绑定、来源授权复核、分页和派生 Dataset 流程。扩展既有 `calculations`，增加输出类型 `char` 和 `url`；数值运算既有 Schema 和行为不变。

受控表达式形式：

```json
{
  "key": "record_url",
  "label": "Record URL",
  "type": "url",
  "expression": {
    "op": "format",
    "template": "/odoo/action-{action_id}/{record_id}",
    "values": {
      "action_id": {"literal": 123},
      "record_id": {"literal": 456}
    }
  }
}
```

仅允许以下固定操作，不执行 Python、`eval`、通用模板引擎、属性访问、索引访问或递归任意表达式。每个 `concat` part、每个 `format` 值都必须是且只能是一个标量字面量或前序 Dataset 列引用；无需先将 Action ID/Record ID 物化为列：

- `concat`：按顺序拼接标量字面量和前序 Dataset 列引用。
- `format`：用简单命名占位符 `{name}` 格式化模板；`values` 中的名称只能绑定一个标量字面量或前序列引用。禁止字段属性/索引、转换标志和格式说明符；未知占位符、未匹配括号或格式错误拒绝；同一有效占位符可以重复使用。
- 格式化仅把既有标量值转换为确定、区域设置无关的文本表示。`None` 输入默认产生空结果（`None`），不输出字面字符串 `None`；布尔值使用 `true/false`，日期使用 ISO 日期，日期时间使用 Odoo 既有序列化形式，整数使用十进制表示。
- 字符串结果设服务端长度上限（建议普通 `char` 4,096 字符、`url` 2,048 字符）；超限返回明确 `SafeToolExecutionError`，不截断产生误导结果。

计算仍只引用同一 Dataset 中的前序列和明确字面量。数值类型只接受现有数值操作；字符串类型只接受上述 `concat`/`format`。Server-side validator 采用 allowlist 和严格键集合，不能从 schema 中传入 callable、Python 代码或额外运算符。

### 3.3 URL 逻辑类型与 Char 存储

- 在逻辑 Schema 中新增 `url`；物理槽位映射到现有 `char_XX`，不新增数据库字段/模型。Char 派生值上限 4,096 字符；URL 上限 2,048 字符。
- URL source 只允许从 Char 字段投影，并通过同一服务端 validator；数值、关系或其它非文本来源不得声明为 URL。Transform 输出和 Worker 输出 Schema 也使用同一 validator。普通 Char 仍保持纯文本行为。
- 初版仅接受绝对 `http://`、`https://` 和单斜杠开头的站内根相对路径（例如 `/odoo/action-123/456`）。拒绝其它 scheme（含 `javascript:`、`data:`、`file:`）、协议相对 URL `//host`、反斜杠、控制字符、外层空白、无 host 的绝对 URL 和用户名/密码形式。HTTP(S) 主机名必须有效。
- 验证在服务器所有写入路径执行；值保持为 URL 逻辑列后，View Generator 才设置 `widget="url"`。非 URL 的 Char 列仍生成普通字段。
- URL widget 仅是链接呈现。点击后的 Action Load、Dataset Owner/TTL 和业务记录 ACL/Record Rules 仍由现有服务端机制判定；URL/ID 不写入 Action 资源登记表，也不作为权限证据。

### 3.4 Schema/视图传播

为避免 URL 列在派生操作中退化或被绕过，新增逻辑类型需同时贯通：

- `search_records` 的列 Schema 与 `transform_result` 的计算结果类型。
- Local Dataset 读写的逻辑类型/Char 槽映射及值校验。
- Local Worker 的 Dataset Schema 和输出 Schema 归一化；Worker 可透传/输出通过验证的 URL，但 URL 构造不依赖 Worker。
- `create_dataset_view` 读取 Header Schema；List XML 对 `url` 类型生成标准 URL widget，其它类型保持原样。
- 搜索、过滤、排序将 `url` 按文本列处理。本次不修改 Excel 导出机制；Office Engine 将来可以自行选择把 URL 导出为超链接。

## 4. 定向测试计划

使用项目现有 Docker Odoo 与 `odoo18e_llm`，通过 Odoo 原生测试和 ORM。不开新环境，不直接 SQL，不调用真实 LLM；模块升级后恢复 8070。

### A. Transform 表达式

1. 保持四则运算现有通过结果及 Schema 兼容。
2. `concat` 拼接常量、Char、整数 Action ID/Record ID；`format` 由简单列占位符生成 `/odoo/action-<id>/<id>`。
3. 验证派生 Schema 类型、物理 Char 槽值、行数、排序/文本筛选、分页结果一致。
4. 缺失列、未来/未知列引用、嵌套/任意对象、Python/属性/索引访问、未知操作符、格式说明符、畸形模板、空值及长度上限均按约定接受或拒绝，不执行表达式代码。
5. 证明无需 `execute_local_script`/Worker：测试直接调用 Runtime 的 `transform_result`，并断言 Worker 未调用。

### B. URL 类型和视图

1. 允许 `https://example.test/path`、`http://example.test/path` 和 `/odoo/action-123/456`；在本地 Docker Odoo 18 浏览器中实际点击 `/odoo/action-<id>/<record-id>` 并确认标准 URL widget 保留站内路径且导航由 Odoo 正常处理。
2. 拒绝 `javascript:`、`data:`、`file:`、`ftp:`、`//host/path`、反斜杠、控制字符、无效 host、凭证 URL 和超长 URL；拒绝时不保留可展示的派生 Dataset。
3. 验证 URL 物理存储在 `char_XX`、逻辑 Schema 保持 `url`，其他 Char 列不被误渲染为链接。
4. 生成的 List View 仅 URL 字段包含 `widget="url"`，确认 Odoo 标准 URL widget 在只读列表中可点击，并覆盖无 scheme/不规范输入均由服务端拒绝而非依赖客户端处理。
5. Worker 输入/输出 URL 类型贯通并应用同一校验；该测试不替代不依赖 Worker 的 Transform 测试。

### C. 权限与资源隔离回归

1. 以用户提供的 Action ID、Record ID 仅生成普通计算数据时，不创建/执行新的 `ir.actions.*`，不读取所指业务记录。
2. URL 生成不会绕过 `agent.use`、Object Access、来源数据授权、Owner、Run、TTL、公司范围或派生 Dataset 授权检查。
3. 禁用/伪造/过期的 Agent Dataset Action 链接仍被现有服务端检查拒绝；不得因 URL widget 加入用户自定义 action/domain/context。
4. 点击指向当前用户无权访问记录的有效 Odoo Action/Record URL，验证 Odoo 原生 ACL/Record Rules 仍拒绝；有权用户可按 Odoo 正常访问。
5. URL 列不能使 Dataset 可编辑；普通 Char、Dataset-only List View、Action 资源登记与已有 owner 隔离测试无回归。

## 5. 验收条件

- 给定一个完整 Dataset 及两个数值 ID，`transform_result` 直接生成 URL 类型派生 Dataset；未调用 Worker。
- 服务器只接受批准的 URL 形态；拒绝的 URL 无法通过 Dataset List View 生成可点击入口。
- View XML 对 URL 逻辑列配置 Odoo URL widget，对普通 Char 不配置。
- 用户提供 ID 作为数据计算不会创建/执行 Action，也不会读取目标记录。
- 现有 Dataset 权限边界和 CC-01/CC-02 定向回归通过。

## 6. 非目标与待评审项

- 不新增 URL Function、Action 管理 Function、业务 API、模型或字段，不让 LLM 调用任意 Odoo Action。
- 不改变 Dataset 引用、只读语义、访问权限、Action 资源生命周期或 Record Rules。
- 不支持 `javascript:` 等可执行协议、任意 scheme、HTML/Markdown 链接语法、任意 Python 或复杂模板语言。
- URL 的实际业务访问继续交给正常 Odoo Action Load 和记录访问机制；本功能只负责受控的数据转换与展示。

以上 URL Scheme 白名单、`format`/`concat` 标量字面量与列引用语义、Char 4,096 和 URL 2,048 字符上限均已由用户确认。实施和真实任务验证按本冻结方案执行。
