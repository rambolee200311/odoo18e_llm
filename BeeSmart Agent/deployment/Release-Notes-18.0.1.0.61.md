# BeeSmart Agent 18.0.1.0.61 发布说明

发布日期：2026-12-21  
制品平台：Linux amd64  
发布类型：源码注释与三语言国际化治理收尾

## 变更

- 修复 Knowledge Transfer 导入/导出向导标题、菜单和字段在简体中文与荷兰语下的翻译。
- 修复 Object Access Rights `Technical Name` 字段的简体中文与荷兰语翻译。
- 使用 Odoo 18 原生国际化导出更新 `wd_agent.pot`，并同步 `zh_CN.po`、`nl_NL.po`。
- 模块版本更新为 `18.0.1.0.61`。

本版本不改变业务逻辑、权限机制、数据模型或 API 契约；不包含 Odoo 原生代码修改。

## 离线安装包

- 文件：`BeeSmart-Agent-18.0.1.0.61-linux-amd64-offline.tar.gz`
- SHA-256：`d9224c1426b711094482e4732e3764cbc7281f016a140480d2619f0decbf17b1`
- 构建环境：`ubuntu@3.79.7.8`，Ubuntu 24.04.5 LTS，Linux amd64。
- 依赖制品：21 个 CPython 3.12 兼容 wheel、94 个系统 `.deb` 依赖；Worker 镜像标记为 `localhost/wd-agent-worker:18.0.1.0.61`。
- `wd_agent/i18n/wd_agent.pot`、`zh_CN.po`、`nl_NL.po` 随模块源码包含在离线包中并受包内 checksum 校验。

构建和校验细节见[正式交付报告](../docs/implementation/Code-Comment-I18n-Governance/正式交付报告-18.0.1.0.61.md)。安装操作见[离线部署操作说明](BeeSmart-Agent-Production-Install-Operations-Guide.md)。

## 验收状态及边界

- PO 格式检查、Odoo 原生翻译导出/导入、三语言定向页面核验及包内 checksum 验证通过。
- Hoot 定向测试保留 2 PASS、1 INCOMPLETE；后端测试保留 7 failed、3 errors，且没有可用于逐用例身份比较的完整基线日志。详见治理[自动化测试报告](../docs/implementation/Code-Comment-I18n-Governance/自动化测试报告.md)。
- 本次没有在生产环境安装或升级，没有调用真实 LLM，没有提交 Git。
- 项目 `AGENTS.md` 和治理报告属于项目源码/文档发布内容，不放入运行时离线安装包。
