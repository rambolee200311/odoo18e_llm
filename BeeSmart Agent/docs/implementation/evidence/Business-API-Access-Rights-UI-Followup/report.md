# Business API Access Rights 管理界面补充记录

日期：2026-12-11

范围：只读注册信息展示、授权配置界面的 Ask Agent 按钮隐藏；不涉及注册机制、授权执行、Runtime、安全边界或数据模型关系。

## 修改

- `wd_agent` 升级至 `18.0.1.0.31`；测试夹具 `wd_agent_api_test` 升级至 `18.0.1.0.2`。
- Business API Access Rights List 增加 API Type、Model、Method。
- Form 增加 API Type、Model、Method 和 Required Object Access Rights。字段均来自可信代码注册表，使用只读、非持久化计算字段。Model/Method 仅对 Model Method 类型显示；其余类型不显示不适用的绑定信息。权限绑定以模型和操作逐行列出，无绑定时显示 None。
- FormView 扩展仅在 `wd.agent.access` 和 `wd.agent.api.access` 两个管理模型隐藏 Ask Agent；普通业务模型表单逻辑不变。

## 验证

- `py_compile`：两个修改的 Python 文件通过。
- XML 解析：Business API 管理视图和 FormView OWL XML 通过。
- Docker Odoo `odoo18e_llm`：模块升级已执行并成功；Odoo Shell 只读核实两个模块版本及字段元数据，新增字段均为 `store=False, readonly=True`。
- 定向 Odoo 自动化测试：`wd_agent_api_test` 汇总记录 13 tests，0 failed，0 errors；新测试覆盖 Model Method、ORM Service、HTTP Stub 的绑定展示和只读/非持久属性。
- 真实浏览器：Business API List 显示 API Type、Model、Method；Model Method 表单显示 `res.partner` / `api_lookup_address` 及 `res.partner: Read`、`res.country: Read`。Object Access Rights 新建未保存表单与 Business API 表单均未显示 Ask Agent。Object Access 测试表单未保存，未新增或修改授权记录。
- Odoo 服务已恢复运行，`http://127.0.0.1:8070/web/login` 返回 HTTP 200。

## 既有问题

升级/测试期间仍出现已知 `Model column.filter.field.info has no table` Registry 日志。该错误也出现在本次改动前归档的 CC-02 全量测试证据中；与本次修改无关，本次未处理。测试中唯一约束冲突和测试 API 故障日志属于现有用例主动覆盖并捕获的负向场景；测试汇总未报告失败或错误。

## 证据

- [Business API List 截图](business-api-list.png)
- [Business API Form 截图](business-api-form.png)
- [Object Access Rights Form 截图](object-access-form.png)
- [定向 Odoo 测试日志（gzip）](focused-test.log.gz)
