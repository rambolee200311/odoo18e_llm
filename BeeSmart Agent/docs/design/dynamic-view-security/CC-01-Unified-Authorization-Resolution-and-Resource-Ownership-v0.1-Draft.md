# CC-01 — Unified Authorization Resolution & Resource Ownership

## 1. 文档状态

| 属性 | 内容 |
|---|---|
| 状态 | Draft v0.1，待评审 |
| 目标 | 集中 Agent 功能权限解析，并将 Agent 临时资源所有权与 Odoo 组成员关系分离 |
| 依赖 | 无；是 CC-02 的强制前置条件 |
| 验收层级 | L1 自动化、L2 组件集成 |
| 禁止事项 | 不改产品范围、生产数据、权限策略；不开展真实模型任务或完整 HVR |

## 2. 目的和架构决策

### AD-01：Agent 功能权限单一解析入口

所有 Agent 功能授权判断使用一个无持久化权限状态、无跨请求缓存的服务端解析入口。功能由一个或多个现有 Odoo 组授予时，按有效组授权并集判断；隐含组由 Odoo 原生接口解析。未知功能码、无效用户或无效组引用失败关闭。

该入口不手工查询/合并 ir.model.access，也不复制 Record Rules。

### AD-02：四类授权职责分离

- Agent 功能资格：统一功能解析入口。
- 业务模型访问：Agent Object Access 全局 grant AND 当前用户 Odoo ACL/Record Rules。
- Business API：可信注册、API Enabled、固定执行绑定与 API 自身业务授权。
- 临时结果所有权：Header owner、Run、TTL、精确资源引用和现有结果 Record Rules。

Odoo 原生 ACL 组授权并集继续由 Odoo 计算。Agent Object Access 保持全局模型级唯一 grant，不能因为用户属于多个 Odoo 组而合并或扩大 Agent grant。Record Rules 的全局与组规则继续采用 Odoo 原生语义。

### AD-03：组成员不等于资源所有者

每用户专属组只作为 View/Action 的粗粒度 UI 可见性过滤。组成员集合不代表 Header 或生成资源的所有者。组被默认用户模板、隐含组或合法管理员操作扩展时，不应拒绝创建结果，也不允许据此授予结果数据访问。

## 3. 范围

### 包含

- 审核 wd_agent 所有 Agent 功能门禁与权限判断调用位置。
- 在现有 Agent Access/Security 服务代码内实现统一功能解析方法，并将现有功能门禁迁移至该入口。
- 保持现有 Odoo ACL、Record Rules、Agent Object Access 和 Business API 授权路径。
- 以 Header.owner_id、run_key、过期时间和 resource_refs_json 校验临时结果 Action/View。
- 调整 owner group 的创建、校验和清理：不要求 users 集合只有 owner；不删除组成员。
- 添加功能并集、隐含组、Object/API 隔离、owner 隔离及清理行为自动化测试和组件集成测试。
- 正确分类功能、Object、Odoo 原生、API 及资源 owner 拒绝。

### 不包含

- CC-02 的 Dataset 强制 List View 路由、Function 移除与历史业务 View 迁移。
- 增加权限配置表、Agent 专属用户组、每用户 Object grant 或新的权限管理 UI。
- 改动普通 Odoo 用户组成员、ACL、Record Rules、Business API 自有授权契约。
- 全浏览器 HVR、真实模型调用、生产环境验证。
- 任意 Odoo 权限记录或用户数据迁移。

## 4. 组件和责任

| 组件 | 变更责任 |
|---|---|
| agent_access.py | 提供统一功能权限接口；继续实现现有 Object grant + 当前用户 Odoo 检查。 |
| agent_runtime.py / Controller | 每个 Agent 功能入口在服务端调用统一功能接口；不得只靠 UI 隐藏或 Prompt。 |
| knowledge_catalog.py、analytics.py、pricing.py 等 | 将已有重复功能门禁委托给共同入口；保留各模型 ACL/Record Rules。 |
| business_api_access.py / Dispatcher | 保持 API 注册/Enabled/固定绑定，不并入 Object 权限，不受功能组并集改变业务 scope。 |
| view_generator.py | 去除 group membership 唯一性作为 owner 断言；创建/解析 Action 时检查 Header owner 与资源引用。 |
| result_set.py | 用 owner/Header/资源登记验证清理资格；不以组成员身份判断资源归属。 |
| tests | 覆盖功能并集、隐含组、拒绝、授权责任隔离、owner 访问及非 owner 拒绝。 |

## 5. 接口契约

### 5.1 统一功能权限入口

建议接口：

- _has_agent_capability(capability_code, user=None) → Boolean
- _check_agent_capability(capability_code, user=None) → True 或结构化访问拒绝

要求：

1. capability_code 是代码中有限、明确、稳定的 Agent 功能标识；不接受模型或用户提供组 ID/XML ID。
2. 允许组列表属于受信任代码定义。有效成员检查由 user.has_group(group_xmlid) 执行，任何一个 grant 组匹配则允许。
3. 只映射当前代码已有功能授权语义；不创建新 Odoo 组，不扩大普通用户或管理员权限。
4. 未知 capability、缺少依赖组或用户无效时拒绝，并记录 capability、user、判断层级和原因。
5. 每次新的入口执行按当前事务环境重算；不缓存至后续任务/请求。
6. Controller、Runtime Dispatch 和模型方法都在可信边界调用。函数暴露时的检查不能替代 dispatch 时再次检查。
7. 管理员维护配置仍同时受 Odoo 原生 ACL/Record Rules 与既有 group 规则约束。

### 5.2 Object Access 契约

保留 _check_model_operation(model, operation, records, field_name)：

- 读取现有唯一模型 grant；不按用户组累加 Agent grant。
- 源业务模型的 Odoo ACL 与记录访问继续在当前用户环境检查。
- 用户有多个 Odoo ACL 组时，使用 Odoo 原生权限合并。
- 不 sudo 读取业务记录，不创建第二份 ACL/Rule evaluator。

### 5.3 资源 owner 契约

Action/View/结果读取必须验证：

- 已登记资源准确属于 Header.resource_refs_json；
- Header.owner_id 等于当前用户；
- run_key、TTL、公司上下文仍有效；
- 实际 Result Row 查询受现有 owner Record Rules 约束。

groups_id 只控制粗粒度 UI 可见性；其成员列表不能替代上述任一检查。

## 6. 迁移范围

1. 不新增或改写数据库授权记录，不修改组成员和 implied_ids。
2. 先审计 Header/资源引用完整度。Header 缺资源引用的历史对象不从名称、用户组或当前 Action 推断所有者。
3. owner group 保留现状及其成员。当前异常只通过移除错误的不变量处理，不能通过清空组或删除用户解决。
4. 历史 Header/Action/View 不做批量迁移；无法证明关系的资源列入 CC-01 迁移报告。
5. Result Set cleanup 只删除精确登记、无残余引用且 owner 关系可验证的 Agent 资源；不得删除引用中的非 Agent 资源。
6. CC-01 不更改 source business model 上的历史 Views/Actions。由 CC-02 处理。

## 7. 验收标准

### L1 自动化

- 同一功能被多个组授予，成员属于任一组即可使用；成员同时属于多个组时权限求并集。
- 直接组和隐含组均能授权；撤销所有授权组后立即拒绝。
- 未知 capability、缺失组引用、非授权用户失败关闭。
- 验证所有既有散落功能判断已统一调用，不存在未纳入盘点的 Agent 专有组门禁。
- Odoo 模型 ACL 多组授权由原生 API 求并集；代码不查询 ACL 明细手工合并。
- Record Rules 不被功能权限并集绕过。
- Agent Object grant 必须存在且操作已启用；管理员身份或组功能权限不绕过它。
- Business API 的 Enabled 与 API 自有授权保持独立，正常 Odoo 方法调用不受 API Enabled 门禁影响。
- owner group 添加非 owner 成员后，创建不会因唯一成员断言失败；数据层仍拒绝非 owner。
- 清理不删除用户、不移除成员、不删除外部仍引用的组/View/Action。

### L2 组件集成

- 真实 Odoo user/group/implied group 模型下验证 feature resolver 和 ORM ACL。
- 通过 Agent Runtime、知识管理/运营配置入口的服务端调用路径验证授权。
- Owner 可打开其已登记结果；非 owner 即使属于显示组仍不能通过 Action Resolver、Dataset Record Rule 或 RPC 读取结果。
- 用户组成员扩展不会改变 Header.owner_id；权限撤销不会重用旧请求的缓存状态。
- 验证异常分类及 ERROR 日志字段，不泄露业务数据、API Key、密码或 Token。

### 通过条件

- 定向自动化和组件集成用例通过。
- 所有失败、修复与重跑记录保留。
- 不存在新权限表、新用户组或权限扩张。
- CC-02 可直接依赖本文接口及通过证据，不需要复制代码判断。

## 8. 依赖和交付

CC-02 依赖 CC-01 最终稳定的功能入口、Object Access 接口、资源 owner 接口及 L1/L2 证据。

关闭时提交独立 IHR、ATR、CC-01 Final Acceptance Report 与更新后的 TDD/SRS 增补。CC-01 关闭不代表 CC-02 真实业务 List View 验收通过。
