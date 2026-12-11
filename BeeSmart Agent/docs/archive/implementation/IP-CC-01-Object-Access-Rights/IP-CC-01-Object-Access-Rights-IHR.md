# IP-CC-01 — Object Access Rights 实施历史记录（IHR）

| 属性 | 内容 |
|---|---|
| 项目 | BeeSmart Agent / `wd_agent` |
| 日期 | 2026-12-11 |
| 冻结契约 | [IP-CC-01 Object Access Rights v1.0](../../../design/IP-CC-01-Object-Access-Rights-v1.0.md) |
| 设计基线 | SRS-Agent-Access-Control v1.2、TDD-Agent-Access-Control v1.1、Implementation Plan v1.1（均已冻结） |
| 状态 | 用户验收通过；IP-CC-01 正式关闭 |
| 环境 | 本地 Docker Ubuntu 24.04 / Python 3.11 / Odoo 18 CE；现有 `odoo18e_llm` 测试库；端口 8070 |
| 模块版本 | `wd_agent` 18.0.1.0.29 |

## 实施交付

1. 新增 `wd.agent.access`，按 `ir.model` 唯一配置 Agent 全局 Read/Create/Write/Unlink；权限默认全部关闭，缺失、停用或对应操作未授权均拒绝。模型操作检查方法 `_check_model_operation` 为私有方法，本 CC 未将它接入 Runtime 工具或完整业务访问路径。
2. 仅 `base.group_system` 获得 `wd.agent.access` ACL。普通 Odoo 用户不能通过 ORM/RPC 读取或修改授权配置。
3. 新增 Odoo 原生 List/Form：Model、Read、Create、Write、Unlink、Active。真实 UI 路径为 **BeeSmart Agent → Configuration → Agent Security → Object Access Rights**。Object Access Rights 菜单序号为 10，为 IP-CC-02 的 API 授权同级菜单保留后续位置；本 CC 未建立 API 模型、动作或菜单。
4. `_check_model_operation` 使用窄范围 `sudo()` 读取 Agent 授权行，随后通过当前调用者环境对目标模型/记录调用原生 `check_access`。管理员身份不能绕过 Agent grant；目标业务记录未以 sudo 读取。
5. 对 SRS/TDD 定义的安全配置模型保持拒绝。本 CC 未提供正式业务数据通用写入路径，未改 Runtime、Prompt、Mapping、Skill、Function 或业务模型 ACL/Record Rules。

## L1 迭代及工程缺陷处理

| 阶段 | 发现 | 最小处理 | 结果 |
|---|---|---|---|
| 首次 Registry 构建 | Odoo 不接受 `ir.model` Many2one 的 `ondelete="restrict"` | 对齐 Odoo 原生模型惯例，改为 `ondelete="cascade"`；唯一性仍由 `model_id` SQL 约束保证 | Registry 构建通过 |
| 测试夹具建立普通用户 | 测试数据库的 `res_partner.autopost_bills` SQL 列为 NOT NULL，但 Registry 无对应字段；普通 ORM 新建联系人因此失败 | 复用现有未关联用户的联系人创建事务内测试用户，不改业务 schema/数据 | 测试夹具通过 |
| Record Rule 用例 | 测试库没有 `base.user_public` XMLID；一次尝试使用了 Odoo 不支持的 `not child_of` 域操作 | 基于现有联系人创建 Portal 测试用户，再通过当前用户 `.has_access("read")` 找到被现有 Record Rule 隐藏的目标记录 | 原生 ACL/Record Rule 断言通过 |
| 唯一约束断言 | Odoo ORM 创建重复行实际抛出 `psycopg2.IntegrityError`，而非 `ValidationError` | 修正测试期望；数据库唯一约束及停用记录不可重复的要求不变 | 负向断言通过 |
| 真实管理员 UI 首次打开 | 真实列表 RPC 因翻译字段按 JSONB 排序，而数据库存储列为 `varchar` 而失败 | 将相关显示名改为非存储 related 字段，模型和 List View 按 `model_id, id` 稳定排序；新增回归测试 | 模块升级后真实 List/Form 可用 |

早期 L1 尝试 1–4 的原因保留在本 IHR，但当时日志曾被后续尝试覆盖，未形成独立原始日志文件。尝试 5–8 的失败日志及尝试 9–12 的日志保留于 `evidence/`。尝试 10 的外层 zsh 使用了只读变量名导致退出码未被记录，不作为通过证据；最终依据尝试 12（18.0.1.0.29）。

## 测试环境与数据清理

- 模块升级/自动化测试期间按环境手册停止并恢复常驻 Docker Odoo；未创建/复制数据库，未访问生产环境。
- 为管理员 List/Form L2 建立了一次性系统管理员测试账号，使用现有未关联用户联系人作为账号联系人；测试结束后删除账号。只读核验确认该账号不存在，原联系人仍存在。临时随机密码保存在权限为 0600 的临时文件，验证后删除，未写入报告或仓库。
- 真实 UI 中创建了一条临时 `Contact` Object Access 行，确认保存与 Active 停用状态可见后通过标准 Odoo UI 删除。只读核验确认 `wd.agent.access` 数据行数回到 0。
- 切换到临时管理员 UI 会话需要退出浏览器中原 `TV-PRIVATE-SKILL-B` 会话。未重置其密码；浏览器当前停留在 Odoo 登录页，需要用户自行重新认证。

## 已知边界

- L1/L2 只证明授权模型、检查方法、管理员配置界面及当前用户原生权限检查组件；不证明 Runtime 全路径已接入。Runtime 接入明确留给后续 IP-CC-03。
- 未实施 API 授权、业务 API、运行时权限撤销路径或完整用户业务任务。
- 测试库启动还会记录既有 `Model column.filter.field.info has no table.` 和其他模块的 Odoo `@api.model` 弃用警告；它们不阻断本轮且未修改。
