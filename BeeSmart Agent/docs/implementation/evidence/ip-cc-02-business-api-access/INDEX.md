# IP-CC-02 原始测试证据

以下文件为各次 Odoo/Docker 测试的原始输出，历史失败保留，不以最终通过记录覆盖。

| 文件 | 说明 |
|---|---|
| `IP-CC-02-L1-run-01.log` | 首轮 108 项全量套件尝试：3 failed、9 error；含既有环境/数据库前置问题及当时的 API 测试夹具失败 |
| `IP-CC-02-L1-focused-run-02.log` | API 定向测试，发现夹具 NameError/Record Rule 断言适配问题 |
| `IP-CC-02-L1-focused-run-03.log` | 修复变量后发现测试用户的模型 ACL 断言配置需调整 |
| `IP-CC-02-L1-focused-run-04.log` | ACL 测试夹具继续调整；保留本次失败证据 |
| `IP-CC-02-L1-focused-run-05.log` | API 定向测试阶段运行记录 |
| `IP-CC-02-L1-acl-targeted.log` | ACL 定向验证日志 |
| `IP-CC-02-L1-final.log` | Business API 定向测试通过 |
| `IP-CC-02-L1-object-access-regression.log` | Business API 与 Object Access 合并回归的中间日志 |
| `IP-CC-02-L1-final-regression.log` | 最终回归：12 项 API + 9 项 Object Access，共 21 项，0 failed、0 error |

独立 cursor 的已提交启用/撤权验证见 [IP-CC-02-L2-cross-cursor.md](IP-CC-02-L2-cross-cursor.md)。

## L2 真实浏览器 UI 证据

| 图片 | 证明内容 |
|---|---|
| `IP-CC-02-L2-menu.png` | Configuration 下 Object Access Rights 与 Business API Access Rights 同级显示 |
| `IP-CC-02-L2-list-empty.png` | 首次进入 API 授权 List，尚无配置行 |
| `IP-CC-02-L2-form-default-off.png` | 标准 Form 创建已注册测试 API，描述由注册表提供，Enabled 默认未勾选 |
| `IP-CC-02-L2-form-enabled.png` | 管理员通过 Form 启用并保存 |
| `IP-CC-02-L2-form-disabled.png` | 管理员保存撤权后 Enabled 未勾选 |
| `IP-CC-02-L2-list-disabled.png` | List 显示测试 API 行及 Disabled 状态 |
| `IP-CC-02-L2-runtime-function-exposure.md` | Enabled 后 Function 实际暴露；Disabled 后移除且其他基础 Function 不变 |

启用/禁用后的实际 Runtime Function 清单核实记录见 [IP-CC-02-L2-runtime-function-exposure.md](IP-CC-02-L2-runtime-function-exposure.md)。

管理员真实 Apps UI 升级后数据库状态核验见 [IP-CC-02-L2-module-ui-upgrade.log](IP-CC-02-L2-module-ui-upgrade.log)。

本证据组仅用于本次 CC 的开发验收，不进入产品 Runtime，也不构成业务正确性门禁。
