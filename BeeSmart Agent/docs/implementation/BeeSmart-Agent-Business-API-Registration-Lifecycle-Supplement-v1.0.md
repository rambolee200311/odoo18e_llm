# BeeSmart Agent Business API 注册生命周期补充调查与技术方案 v1.0

**状态：** 补充调查完成，技术方案待评审  
**范围：** 源码审查及本地只读 ORM 核实  
**约束：** 未修改源码、权限配置或数据库；未调用真实 LLM；未重新打开 CC-01 或 CC-02。

本文补充《BeeSmart Agent Business API Registration and Authorization Investigation v1.0》，重点记录可信静态 API 注册如何进入运行时、配置记录如何管理，以及 API 返回值与 Local Data Workspace 的边界。

## 1. 结论摘要

1. `wd_agent_api_test` 通过依赖 `wd_agent` 的独立 Odoo Addon，在 Python 模块导入时调用 `register_business_api()` 注册固定 API 描述及执行绑定。新增采用现有三种适配类型之一的 API，不需要修改 `wd_agent` 核心源码。
2. 静态注册表是 Python 进程内的 `_REGISTRY`；API 是否允许调用则由共享数据库中的 `wd.agent.api.access` 记录及 `enabled` 字段决定。两者是分开的生命周期。
3. 当前不会为新注册项自动创建 Access 记录。管理员必须在 Business API Access Rights 中手工新建记录并启用。表单的 API Code 选择项可以包含已安装 Provider 注册项，但列表只展示已存在的数据库记录。
4. 当前 API 授权没有按用户组配置。`agent.use` 用户看到同一批 Enabled API；Function 暴露按“静态注册 + Provider 已安装 + Access 记录启用”过滤，Dispatch 再检查相同状态及参数，但没有逐 API 的调用者组授权。
5. API 参数 Schema 会交给 Responses API；服务端目前只做顶层必填项、额外属性、基础类型和 enum 检查，不递归验证嵌套对象或数组项。注册表没有返回值 Schema，返回值只要求可 JSON 序列化。
6. API 返回值作为普通 JSON Function Output 送回模型；当前不会自动物化成 Local Data Workspace Dataset。`create_dataset_view` 只接受本任务中由现有 Dataset 工具产生的 `result_ref`。
7. 用户提出的最小优化可复用现有 Access 模型及可信注册表完成。建议将授权记录同步、Enabled、Authorized Groups、统一授权检查放在现有 API Access 模型中，不引入新的注册框架。新增 API 的默认状态应为 Disabled 且没有获授权组；已有启用 API 的迁移须明确保留既有调用范围。

## 2. 实际实例：`wd_agent_api_test`

### 2.1 文件结构

```text
BeeSmart Agent/wd_agent_api_test/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   ├── api_definitions.py
│   ├── api_test_state.py
│   └── res_partner.py
├── security/
│   └── ir.model.access.csv
└── tests/
    ├── __init__.py
    └── test_business_api_access.py
```

`__manifest__.py` 将 `wd_agent` 声明为依赖；`__init__.py` 导入 `models`；`models/__init__.py` 再导入实现及注册定义。导入 `api_definitions.py` 时，文件顶层的 `register_business_api()` 即执行。

实际清单及导入代码：

```python
# wd_agent_api_test/__manifest__.py
{
    "name": "BeeSmart Agent Business API Test Fixtures",
    "version": "18.0.1.0.3",
    "depends": ["base", "wd_agent"],
    "data": ["security/ir.model.access.csv"],
    "installable": True,
    "application": False,
}

# wd_agent_api_test/__init__.py
from . import models

# wd_agent_api_test/models/__init__.py
from . import res_partner
from . import api_test_state
from . import api_definitions
```

### 2.2 实际静态注册代码

以下是 `wd_agent_api_test/models/api_definitions.py` 中实际注册的 `partner.lookup_address` 定义。该 API 是测试夹具，不是生产业务 API。

```python
from odoo.addons.wd_agent.models.business_api_registry import register_business_api

register_business_api(
    api_code="partner.lookup_address",
    name="Partner Address Lookup (Test Only)",
    description="Read the first visible contact matching a name and return its address fields.",
    api_type="model_method",
    provider_module="wd_agent_api_test",
    model="res.partner",
    method="api_lookup_address",
    parameters={
        "type": "object",
        "properties": {"name": {"type": "string", "description": "Contact name to search with ilike."}},
        "required": ["name"],
        "additionalProperties": False,
    },
    effects=("read",),
    transaction_boundary="odoo_savepoint",
)
```

此文件还注册 `test.fixture.orm_service`、`test.fixture.model_method`、`test.fixture.http_stub`、`test.fixture.controlled_sudo` 四个隔离测试 API。它们用于测试适配器、savepoint 及受控 sudo 行为，不属于可供业务使用的库存或联系人 API。

### 2.3 实际固定业务方法

`wd_agent_api_test/models/res_partner.py` 扩展 `res.partner`。注册项只指定固定模型和公开方法名；方法使用当前 Odoo `env` 执行查询，并在入口再次检查 API Access。

```python
from odoo import api, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    @api.model
    def api_lookup_address(self, name):
        """Test-only public entry; direct RPC calls still require the API grant."""
        self.env["wd.agent.api.access"]._check_api_access(
            "partner.lookup_address", {"name": name},
        )
        return self._api_lookup_address_impl(name)

    def _api_lookup_address_impl(self, name):
        partners = self.env["res.partner"].search(
            [("name", "ilike", name)], order="id asc", limit=1,
        )
        if not partners:
            return {}
        values = partners.read(["street", "street2", "city", "zip", "country_id"], load=False)[0]
        country_name = False
        country_code = False
        country_value = values.get("country_id")
        country_id = country_value[0] if isinstance(country_value, (list, tuple)) else country_value
        if country_id:
            countries = self.env["res.country"].browse(country_id).read(["name", "code"], load=False)
            if countries:
                country_name = countries[0].get("name") or False
                country_code = countries[0].get("code") or False
        return {
            "street": values.get("street") or False,
            "street2": values.get("street2") or False,
            "city": values.get("city") or False,
            "zip": values.get("zip") or False,
            "country_name": country_name,
            "country_code": country_code,
        }
```

以上是完整 `res_partner.py` 实现。方法不使用 `sudo()` 读取联系人或国家数据，因此 Odoo ACL、字段访问和 Record Rules 仍由当前用户 ORM 执行。

### 2.4 是否需要修改 `wd_agent` 核心

对现有注册契约而言，新增 API **不需要修改 `wd_agent` 核心源码**。Provider Addon 需要：

- 在 manifest 中依赖 `wd_agent` 和实际业务模块；
- 提供固定的 Model Method 或已支持的 Service Handler；
- 在导入路径中调用现有 `register_business_api()`；
- 提供自己的业务授权及数据范围逻辑，并为业务模型配置其需要的 Odoo ACL；
- 安装/升级 Provider Addon，然后由管理员在现有 Business API Access Rights 中创建并启用 Access 记录。

如果新增适配器类型、改变 Function Dispatch 契约、需要由 Business API 返回结果直接创建 Workspace Dataset，或改变现有授权机制，则需修改 `wd_agent`。这类需求超出现行静态注册 API 的扩展边界。

## 3. 注册、Access 配置及运行时调用链

```mermaid
flowchart LR
    A[独立 Provider Addon 导入 api_definitions.py] --> B[register_business_api]
    B --> C[进程内静态 _REGISTRY]
    C --> D[wd.agent.api.access 读取已安装 Provider]
    D --> E[Enabled Access 记录]
    E --> F[Runtime _tool_definitions 暴露 Function]
    F --> G[Responses API 返回 Function Call]
    G --> H[Runtime _execute_tool]
    H --> I[_dispatch_function / _check_api_access]
    I --> J[固定 Model Method 或 Service Handler]
    J --> K[当前 Odoo env ORM / API 自身业务授权]
    K --> L[JSON Function Output 返回 Responses API]
```

关键调用链：

1. Odoo 导入 Provider Python Addon，`models/__init__.py` 导入 `api_definitions.py`，静态调用 `register_business_api()` 填充进程内注册表。
2. `WdAgentAPIAccess._available_registrations()` 仅保留 `provider_module` 在当前数据库状态为 `installed`、`to install` 或 `to upgrade` 的注册项。
3. `WdAgentRuntime._tool_definitions()` 遍历 `_enabled_descriptors()`，将 Enabled 的描述和参数 Schema 转成 Responses Function。
4. Responses 返回 Function Call 后，`_execute_tool()` 将 `business_api__...` 路由至 `_dispatch_function()`；Dispatch 再执行 `_check_api_access()`，之后才调用固定执行绑定。
5. 返回值经 `json.dumps()` 验证可序列化，然后在 `run_turn()` 中变为 `function_call_output`，交给后续 Responses 请求。

对应当前源码：

| 责任 | 位置 | 实际方法/内容 |
|---|---|---|
| 静态注册定义 | `wd_agent/models/business_api_registry.py:22-24, 58-83` | `register_business_api()` 参数、描述对象及重复注册检查 |
| 进程内注册表 | 同文件 `:15, 86-99` | `_REGISTRY`、查询注册项；没有 unregister API |
| Provider 过滤 | `wd_agent/models/business_api_access.py:54-77` | `_installed_provider_names()`、`_available_registrations()` |
| Access 启用检查 | 同文件 `:118-163` | `_enabled_descriptors()`、`_check_api_access()` |
| 固定绑定执行 | 同文件 `:195-247` | `_dispatch_function()`、savepoint、ORM 方法/handler 调用及异常转换 |
| Function 暴露 | `wd_agent/models/agent_runtime.py:936-941, 1037-1045` | 先检查 `agent.use`，再暴露 Enabled API Function |
| Function Dispatch | 同文件 `:1047-1051, 1087-1088` | 每次执行重查 `agent.use`，Business API 路由至 Access 模型 |
| Function Output | 同文件 `:615-620` | 将 JSON 结果作为 Responses 的 `function_call_output` |

## 4. 生命周期调查

| 事件 | 现有实际行为 | 影响/风险 |
|---|---|---|
| Provider 模块安装 | `odoo/modules/loading.py:186` 调用 `load_openerp_module()`；Addon Python 导入触发 `api_definitions.py`。`post_init_hook` 只在新安装时调用。 | 静态描述进入当前进程 `_REGISTRY`；不会因此自动创建 `wd.agent.api.access` 行。管理员仍需创建并启用记录。 |
| Provider 模块升级 | Odoo 在模块图加载期间导入模块。`register_business_api()` 对完全一致描述幂等；若在同一 Python registry 中再次以同一 `api_code` 注册不同稳定元数据，会抛 `ValidationError`。 | 已安装进程的 Python module 受 `sys.modules` 缓存，原地升级不保证重新执行已缓存的模块导入；部署 Python 代码变更后应按正常 Odoo 发布流程重启所有 Odoo Worker，再升级/加载模块。Access 行按 `api_code` 存储，升级本身不重建该行。 |
| Provider 模块卸载 | 当前 Provider 没有 `uninstall_hook`。Odoo `loading.py:552-579` 提供 uninstall hook 生命周期；注册表没有 unregister。Access 模型按模块安装状态过滤注册项。 | Provider 卸载后其 API 不再通过 `_available_registrations()` 进入 Function 列表，但中央 `wd.agent.api.access` 行不会因 Provider 卸载而自动删除或停用。重装同一 Provider 时，若遗留行仍 `enabled=True`，API 会重新变为 Enabled。 |
| Odoo 重启 | 新 Python 进程重新导入 Addon 并重建进程内 `_REGISTRY`；数据库 Access 记录保留。 | 代码发布或描述变更应重启以确保载入新注册定义。Enabled 是数据库状态，重启不会自动关闭它。 |
| 多 Worker | `_REGISTRY` 为模块级 Python 数据，不是数据库注册表。Odoo `service/server.py:836-847` 使用 `os.fork()` 派生 Worker；Worker 得到当时的进程内注册状态，各进程没有跨进程注册表同步。 | 所有 Worker 必须运行同一份 Provider 代码并由一致的 Odoo registry 启动。发布后要完整重启服务/Worker；不能依靠某个 Worker 的 Python 状态自动传播。Enabled/Authorized Groups 作为数据库行可由请求时查询读取。 |

`wd_agent` 当前 `post_init_hook` 仅导入固定 Knowledge Catalog，`wd_agent_api_test` manifest 的 `data` 仅包含测试模型 ACL；两处均没有 API Access 行自动同步逻辑。

## 5. 管理界面是否自动展示注册项

**当前答案：必须由管理员手工创建 Access 行。**

`wd.agent.api.access` 中 `api_code` Selection 的候选值来自 `_selection_registered_api_codes()`，因此“新建表单中的 API Code 下拉项”可由已安装 Provider 的静态注册项动态生成。但模型列表读取的是数据库中的 Access 记录；没有记录的静态 API 不会自动生成列表行。

本地只读 ORM 核实结果（数据库 `odoo18e_llm`，2026-12-17）：

```text
REGISTERED_CODES=
  partner.lookup_address
  test.fixture.controlled_sudo
  test.fixture.http_stub
  test.fixture.model_method
  test.fixture.orm_service
ACCESS_ROWS=
  partner.lookup_address (enabled=True)
REGISTERED_WITHOUT_ROW=
  test.fixture.controlled_sudo
  test.fixture.http_stub
  test.fixture.model_method
  test.fixture.orm_service
ENABLED_DESCRIPTORS=
  partner.lookup_address
```

这证明五个注册项都已进入当前运行数据库可见的静态注册集合，但列表只有一条 Access 行；没有行的四个 API 不能由 `_enabled_descriptors()` 暴露。`partner.lookup_address` 被启用后，当前所有具有 `agent.use` 的用户都能在其 Runtime Function 列表中看到它；Access 表中没有 `user_id` 或 `group_id`。

当前管理员可在 BeeSmart Agent 的 Security / Business API Access Rights 菜单手工新建一行，选择 API Code 并设置 Enabled。该菜单/action 仅向 `base.group_system` 显示，模型 ACL 也仅给 `base.group_system`。API Code 是可选的注册编码；API Name、Description、Type、Model、Method 是从可信静态注册表计算出的只读字段。当前表单没有 Authorized Groups。

## 6. 参数 Schema、返回结构与 Workspace 交付

### 6.1 参数 Schema

- `register_business_api(parameters=...)` 要求参数根节点是 object，有 `properties`，并要求 `additionalProperties=False`；`required` 中的名称必须是已声明属性。注册项把同一参数 Schema 暴露给 Responses Function。
- 当前 `_validate_arguments()` 在 Dispatch 时检查：arguments 为字典、缺少/多余顶层参数、每个现有顶层参数的基础 Python 类型及 `enum`。
- 当前校验不递归验证嵌套 object 的属性、不校验数组 `items`，也没有完整 JSON Schema 验证器。Business API 实现应对日期范围、数值区间、记录 ID、数组元素和互相依赖参数做自己的业务校验。
- Boolean 和 integer 有特别区分，避免 Python 中 `bool` 被误当成 `int`。

### 6.2 返回结构

当前 registry 不接受/保存 `returns` Schema。Dispatch 只用 `json.dumps(result, ensure_ascii=False)` 检查结果可 JSON 序列化，未按结构、字段或大小验证返回值。Function Output 将完整 JSON 返回给模型。

因此开发 API 时应在静态描述中清楚说明输出语义，并在 Addon 单元/集成测试中锁定返回字段、类型及空结果行为。若输出过大，不应默认把所有明细行一次性返给模型；API 的分页/聚合业务契约须由开发者定义。当前 Runtime 没有替 API 自动提供分页语义。

### 6.3 Workspace Dataset 交付

Business API 返回值当前是普通 Function Output，不是 Workspace Dataset，也没有隐式存入 `local_results`。`run_turn()` 调用 `_dispatch_function(name, arguments)` 时没有传入 `run_key`、Workspace 结果引用或 Dataset 创建上下文。

当前自定义查询列表由 `search_records(result_mode="local", columns=...)` 建 Dataset，或由 `transform_result` / `execute_local_script` 输出新的 Dataset；`create_dataset_view(result_ref=...)` 只接受这种已有 Dataset 引用。它不会把 Business API 返回的字典/行数组转换成 Dataset。

因此：

- 小型 API 结果可以作为 JSON 返回给 LLM，由 LLM 总结给用户。
- 如果目标是由现有工具展示业务 ORM 查询，使用 `search_records` 的 Local Data Workspace 路径。
- 如果未来要求将 API 自行计算的结果原样交付为 Dataset/List View，需单独批准并设计对现有 Workspace 的最小接入点；这不属于当前 API 注册生命周期优化，也不能只靠 Provider Addon 将 JSON 假装成 `result_ref`。

## 7. 示例：库存移动历史查询 API

以下是**新 Provider Addon 的开发示例，不是当前已实现源码，也未执行真实调用**。为避免把“库存移动历史”误称成某日库存余额，示例只查询完成态 `stock.move.line` 的期间移动记录；不计算 on-hand/as-of balance。

本地 `odoo18e_llm` 只读 ORM 元数据检查确认：`stock.move.line` 包含 `date` (Datetime)、`state` (Selection)、`product_id` (Many2one → `product.product`)、`location_id` / `location_dest_id` (Many2one → `stock.location`)、`quantity` 与 `qty_done` (Float)、`product_uom_id` (Many2one → `uom.uom`)、`company_id` (Many2one → `res.company`)、`picking_id` (Many2one → `stock.picking`) 及 `move_id` (Many2one → `stock.move`)。本次调查只确认字段/关系存在，没有验证 `quantity` 与 `qty_done` 的业务口径或任何历史库存计算规则。

若业务要“截至日期库存余额”，另需确认期初余额、纳入的库位、公司、内部移动和盘点调整、单位换算、业务时区及结束边界；本示例不替用户作这些决定。

### 7.1 Addon 文件结构

```text
wd_agent_stock_history/
├── __init__.py
├── __manifest__.py
└── models/
    ├── __init__.py
    ├── api_definitions.py
    └── stock_history.py
```

### 7.2 Addon manifest 与导入

```python
# __manifest__.py
{
    "name": "BeeSmart Agent Stock Movement History API",
    "version": "18.0.1.0.1",
    "depends": ["base", "stock", "wd_agent"],
    "data": [],
    "installable": True,
    "application": False,
}

# __init__.py
from . import models

# models/__init__.py
from . import stock_history
from . import api_definitions
```

### 7.3 固定 API 定义

```python
# models/api_definitions.py
from odoo.addons.wd_agent.models.business_api_registry import register_business_api

register_business_api(
    api_code="stock.movement.history",
    name="Stock Movement History",
    description=(
        "Read completed stock movement lines in a UTC datetime interval. "
        "Returns movement rows, not a calculated on-hand balance."
    ),
    api_type="model_method",
    provider_module="wd_agent_stock_history",
    model="stock.move.line",
    method="api_get_movement_history",
    parameters={
        "type": "object",
        "properties": {
            "date_from": {"type": "string", "description": "Inclusive UTC datetime in YYYY-MM-DD HH:MM:SS format."},
            "date_to": {"type": "string", "description": "Exclusive UTC datetime in YYYY-MM-DD HH:MM:SS format."},
            "company_id": {"type": "integer"},
            "product_id": {"type": "integer"},
        },
        "required": ["date_from", "date_to", "company_id"],
        "additionalProperties": False,
    },
    effects=("read",),
    transaction_boundary="odoo_savepoint",
)
```

### 7.4 业务方法

```python
# models/stock_history.py
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    @api.model
    def api_get_movement_history(self, date_from, date_to, company_id, product_id=None):
        # Preserve a direct-call guard as in the existing test Model Method.
        self.env["wd.agent.api.access"]._check_api_access(
            "stock.movement.history",
            {
                "date_from": date_from,
                "date_to": date_to,
                "company_id": company_id,
                **({"product_id": product_id} if product_id is not None else {}),
            },
        )
        start = fields.Datetime.to_datetime(date_from)
        end = fields.Datetime.to_datetime(date_to)
        if not start or not end or start >= end:
            raise ValidationError("date_from must precede date_to.")
        if isinstance(company_id, bool) or not isinstance(company_id, int):
            raise ValidationError("company_id must be an integer.")
        if product_id is not None and (isinstance(product_id, bool) or not isinstance(product_id, int)):
            raise ValidationError("product_id must be an integer when supplied.")

        domain = [
            ("state", "=", "done"),
            ("date", ">=", fields.Datetime.to_string(start)),
            ("date", "<", fields.Datetime.to_string(end)),
            ("company_id", "=", company_id),
        ]
        if product_id is not None:
            domain.append(("product_id", "=", product_id))

        lines = self.search(domain, order="date asc, id asc")
        # Current-user ORM and record rules apply. Do not sudo business rows.
        rows = lines.read(
            ["date", "product_id", "quantity", "qty_done", "product_uom_id",
             "location_id", "location_dest_id", "picking_id", "move_id", "company_id"],
            load=False,
        )
        return {
            "date_from": fields.Datetime.to_string(start),
            "date_to": fields.Datetime.to_string(end),
            "company_id": company_id,
            "row_count": len(rows),
            "movements": rows,
        }
```

此代码是设计示例，不能未经业务及自动化测试直接部署。生产实现还应明确选择 `quantity` 或 `qty_done` 的业务定义、字段读取范围、可见公司和位置，并决定大量历史行如何分页。若方法使用受控 `sudo()`，API 本身必须在 sudo 前校验调用者、操作范围和返回数据范围；不得把 API Enabled 当作业务数据权限。

### 7.5 从安装到 Agent 调用

1. 将 `wd_agent_stock_history` 放入 addons path；升级应用列表并安装该模块。因其依赖 `stock` 和 `wd_agent`，固定模型、方法及注册代码在 Odoo 模块加载时解析。
2. **按当前实现**，管理员随后在 Business API Access Rights 新建 `stock.movement.history` 记录，先保持 Disabled，检查注册信息，再按需启用。当前界面没有按组授权字段。
3. 新对话中，若用户有 `agent.use` 且 API Enabled，Runtime 将 `business_api__stock_movement_history` 作为 Function Schema 提交给 Responses。
4. 模型可调用类似参数：

```json
{
  "date_from": "2026-12-01 00:00:00",
  "date_to": "2026-12-08 00:00:00",
  "company_id": 1,
  "product_id": 42
}
```

5. Runtime 再走 `_dispatch_function()`；Access 检查成功后，Odoo 调用固定的 `stock.move.line.api_get_movement_history()`。Odoo 当前用户权限和 Record Rules 作用于普通 ORM 查询。
6. 方法返回 JSON 结构后，Runtime 把它序列化为 Function Output 发回 Responses。当前这份 `movements` 数组是模型上下文中的 API 返回数据，不是 Workspace Dataset，也不能直接传给 `create_dataset_view`。

## 8. 用户提出的最小优化方案评估

| 建议 | 当前差距 | 最小实现方向 | 评估 |
|---|---|---|---|
| 统一展示全部已注册 API | 列表只显示已有 Access 行；注册与配置分开。 | 复用 `wd.agent.api.access`，增加幂等同步方法，为已安装 Provider 的每个注册项建立缺失行，默认 Disabled；每次注册表/Provider 生命周期同步时调用。避免新模型和新注册表。 | 可行。同步必须只创建缺失记录、不覆盖管理员设置，并处理多 Worker 同步时唯一约束竞争。 |
| 静态注册元数据只读 | `api_name` 等计算字段只读；新建时可选择 `api_code`，存量记录表单仍可改 API Code。 | API Code 创建时可选，保存后只读；name/description/type/model/method/parameter schema 等只来自静态注册。管理员只维护 Enabled 与 Authorized Groups。 | 可行；固定绑定不可由数据库行改写。 |
| API 用户组授权采用并集 | Access 模型目前没有 user/group 字段；任一 `agent.use` 用户可调用任何启用 API。 | 在现有 Access 模型增加 `authorized_group_ids`；授权条件为当前用户有 `agent.use`，API Enabled，且有效 Odoo 组中任一组命中授权组。使用 Odoo 原生隐含组解析/成员关系，不另写 ACL 或 Record Rule 解析器。空授权组建议默认拒绝。 | 可行，与多组权限并集一致。需确定组字段在用户 UI 中的含义及空值行为。 |
| Function 暴露/Dispatch 共用 API 检查 | `_enabled_descriptors()` 与 `_check_api_access()` 都基于静态注册和 Enabled，但没有用户组判断，也不是统一的用户级授权入口。Dispatch 已重查，不依赖 Function 暴露作为唯一门禁。 | 在现有 Access 模型增加一个 API 级 `_check_api_authorization(api_code, user)`；Function 暴露和每次 Dispatch 都调用同一授权方法。Dispatch 在授权后另做参数 Schema 校验、固定 Adapter 校验及事务调用。保留每次执行重新检查。 | 推荐。把“授权结果”与“参数合法性”分开，避免 Function Schema 暴露条件和实际调用条件漂移。 |
| Business API 与 Agent Object Access 独立 | 当前已独立：`wd.agent.api.access` 的 Enabled 行控制 API；API 内通过当前用户 ORM，或按清晰业务契约自行完成调用者与数据范围授权。 | 保持独立。不得以 `wd.agent.access` 的模型 CRUD grant 作为 API 调用先决条件；API 内 ORM 权限、Agent API 授权、业务授权仍各司其职。 | 应保留。 |
| 保留可信静态注册、不增加注册框架 | 当前 `_REGISTRY`、固定 Method/Handler、参数 Schema、Provider 模块过滤均已存在。 | 只增强现有 `wd.agent.api.access` 的配置及同步逻辑；不允许数据库配置 Executor/模型方法/URL。 | 符合最小变更原则。 |

### 8.1 推荐的授权契约

```text
Function 可暴露 / 可执行，当且仅当：
  1. 调用用户具备 agent.use；
  2. API Code 存在于可信静态注册表；
  3. Provider Addon 在当前数据库处于可用安装状态；
  4. 对应 Access 行 Enabled；
  5. 用户全部有效 Odoo 组与 Authorized Groups 至少交集一个。
```

步骤 1、2、3、4、5 都应由同一个 API 授权入口核查；暴露 Function 只影响模型能否选择调用，Dispatch 仍须对实际调用重新核查。随后才校验参数 Schema 并执行固定调用绑定。

### 8.2 已有 API 授权迁移

当前 `agent.use` 来自 Odoo `base.group_user` 的 Capability Resolver 映射，系统管理员的隐含组也由 Odoo 原生 `has_group()` 解析。若新版本要求 API 组授权，建议迁移既有 Enabled API 的 `authorized_group_ids` 至 `base.group_user`，使当前具备 `agent.use` 的内部用户保留原有调用范围；管理员之后可逐 API 收窄。新创建 Access 行默认 `enabled=False`、授权组为空，管理员明确选择目标组后再启用。

此迁移要在契约中固定“空 Authorized Groups = 拒绝”，避免新 API 因未填授权组而对所有 Agent 用户开放。迁移只改 Business API 的调用授权配置，不增加或更改 Agent Object Access，不给业务模型补 ACL，也不修改业务数据规则。

### 8.3 Provider 卸载及注册行生命周期

建议继续保留 Access 记录而不级联删除，但 Provider 卸载时将其相关 API 自动置为 Disabled；UI 可保留记录并标记 Provider 未安装。Provider 重装时不会因旧 Enabled 值而静默恢复运行；管理员确认后再启用。

该同步可复用现有 Access 模型及 Odoo 模块生命周期 hook。需要在实现契约中明确同步触发点、唯一约束竞争处理，以及升级时不覆盖现有 Enabled/Authorized Groups。它不是独立注册引擎。

推荐的最小实现挂点是为现有 `WdAgentAPIAccess` 增加幂等的 `_sync_registered_api_accesses()`，并在该模型的 registry `_register_hook()` 中调用。它读取当前 Python 注册表及当前 DB 的 Provider 安装状态：为可用注册项补建缺失 Access 行（Disabled、无 Authorized Groups），保留现有管理员值；对 Provider 已卸载的残留记录保留记录但置 Disabled。该方法必须处理重复 registry load 和多个 Worker/进程并发建行的唯一约束竞争。部署前应以安装、升级、卸载及双 Worker 并发 L1/L2 用例验证此挂点；本报告不把这一建议当作已实现行为。

## 9. 调查确认及待决项

已确认：

- 当前注册由可信 Addon 源码静态完成；API Access 配置在数据库中独立维护。
- 当前没有 per-API 用户组授权；API Enabled 对所有有 `agent.use` 的用户开放。
- 新注册不会自动产生 Access 行；管理员要手工建立。
- API 结果是 Responses Function Output；未接入 Workspace Dataset 的写入或转换路径。
- 安装、重启和 Worker 生命周期按 Odoo Addon 导入及进程内静态注册工作；卸载后 Access 行的残留 Enabled 状态存在重新安装风险。
- 库存示例仅验证了字段元数据，不验证历史数量业务语义；示例未运行、未注册、未调用。

建议评审时确认：

1. 是否冻结 API Access 自动同步规则：新增行默认 Disabled，绝不覆盖已有管理员设置。
2. 是否确认 `Authorized Groups` 为空时拒绝调用；既有 Enabled API 迁移至 `base.group_user` 以保留当前 `agent.use` 用户范围。
3. 是否确认 Provider 卸载时保留 Access 行但自动置 Disabled。
4. 本轮优化是否只处理 Function 暴露及调用授权；API 返回值转 Workspace Dataset 是否继续保持现状并作为单独需求评估。

## 10. 关键源码索引

- `BeeSmart Agent/wd_agent/models/business_api_registry.py:1-99`：可信静态注册 API、固定执行绑定及进程内注册表。
- `BeeSmart Agent/wd_agent/models/business_api_access.py:27-247`：API Access ORM、Provider 安装过滤、Enabled 检查、参数检查、Dispatch 与事务。
- `BeeSmart Agent/wd_agent/views/business_api_access_views.xml:3-52`：仅系统管理员可见的现有管理列表与表单。
- `BeeSmart Agent/wd_agent/models/agent_runtime.py:936-1045,1047-1089`：Function 暴露和 Runtime Dispatch。
- `BeeSmart Agent/wd_agent/models/agent_runtime.py:615-620`：Function Output 返回 Responses。
- `BeeSmart Agent/wd_agent_api_test/__manifest__.py`、`models/__init__.py`、`models/api_definitions.py`、`models/res_partner.py`：实际 Provider Addon 实例。
- `odoo/modules/module.py:370-392`、`odoo/modules/loading.py:175-205,239-255,552-579,607-617`：Python Addon 导入、安装 hook、卸载 hook 和 registry hook 生命周期。
- `odoo/service/server.py:836-847,1034-1055`：Odoo 多进程 Worker 派生。

**本次仅新增本调查及技术方案文档；产品源码、Access 配置、数据库及运行权限均未变更。**
