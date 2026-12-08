# IP-CC-01 实施历史记录（IHR）

| 属性 | 内容 |
|---|---|
| 项目 | BeeSmart Agent / `wd_agent` |
| 日期 | 2026-12-08 |
| 设计基线 | 冻结 SRS v1.0、TDD v1.0、Implementation Plan v1.0、IP-CC-01 v1.0 |
| 状态 | 验收通过，IP-CC-01 正式关闭 |
| 数据库 | 现有 `odoo18e_llm`；未创建新数据库 |

## 实施记录

1. 新增 `wd.agent.knowledge.document`、`wd.agent.knowledge.version` 两个持久模型和临时版本比较向导。目录记录稳定 code、类型、启停、范围、别名、模型提示、来源路径和 Skill—Mapping 关联；版本记录 Markdown 正文、内容哈希、来源快照、状态、创建/发布/恢复者与时间。
2. 发布和恢复先锁定 Document 行，在同一数据库事务内更新版本状态、当前版本指针及审计字段。已发布/历史正文不可变；仅 Draft 可编辑或删除；版本号使用同一 Document 内的最小空闲正整数。
3. 增加 ACL、记录规则和字段组：普通用户只读 active Document 与当前 published 版本；管理员使用现有 `base.group_system` 管理目录。版本与文档关联、状态及关联种类由服务端校验。
4. 增加 Odoo 原生 Knowledge Catalog、Document/Version List/Form、版本比较向导及管理员菜单。没有新增 OWL 管理界面。
5. 将模块中的六套 Mapping 和五份 Skill 按固定文件清单迁移为 11 条目录记录及首个发布版本。正文逐字保留并核验 SHA-256。Skill—Mapping 只导入现有静态路由明确声明的四组。
6. 迁移期间发现 Odoo 原生 JSON 字段控件不可直接编辑，因此目录别名/模型提示改用逐行 Text，版本来源 JSON 以规范化 JSON 文本存储。增加 `.10` 类型迁移。
7. `.10` 类型变更后数据库核验发现六套 Mapping 的别名/模型提示为空。增加 `.11` 迁移：仅在源正文与哈希匹配、目标元数据字段为空时按当前静态映射规则回填；非空值、正文、版本、关联和 Runtime 路径均不覆盖。实际回填 6 条 Mapping。
8. 保留 Runtime 从模块 Markdown 文件加载 Mapping/Skill 的现状；未修改 Prompt、工具 Schema、Thread、Message、ORM 工具或 Runtime 知识加载方法。

## 版本与数据库升级

- IP-CC-01 初次实施将 `wd_agent` 升级为 `18.0.1.0.11`；本次验收后显示修正已升级至 `18.0.1.0.12`，当前数据库最新版本与安装版本均为 `18.0.1.0.12`。
- 使用已登录 Odoo 管理界面执行模块升级；升级后通过界面及只读 ORM 核验。所有步骤复用 `odoo18e_llm`。
- 数据库核验：11 Documents（6 Mapping、5 Skill），11 个当前发布版本，4 条 Skill—Mapping 关联；6 个 Mapping 的别名和模型提示均已填充。别名、模型提示和来源 JSON 字段的 ORM 类型为 Text。

## 测试期间修正记录

- 第一轮测试夹具创建用户时遇到现有数据库 `res_partner.autopost_bills` NOT NULL/schema 不一致。测试改为复用现有普通内部用户；未修改业务模型或业务数据。
- 修正了测试断言与实际静态 Mapping 标题不一致、重复键断言类型不正确、Odoo `TransactionCase` 代理游标不能证明独立事务等测试问题。行锁测试改为在独立数据库事务中以短 `lock_timeout` 验证第二事务无法取得相同 Document 行锁。
- 上述均为可复现的测试夹具/断言问题；未改变产品范围或运行时行为。

## 未实施

IP-CC-02 的知识选择模式、Runtime Catalog Resolver、关联 Mapping 自动加载及 Knowledge Manifest 均未实施；未调用大模型、未执行 PVT，也未改变现有 Mapping/Skill 正文。

## 验收后显示修正与关闭

1. 用户验收通过后要求修正 Current Published Version 的显示名称。`WdAgentKnowledgeVersion._compute_display_name` 现在依赖所属 Document 名称和 `version_no`，显示格式为“知识名称 vN”；未修改 Catalog 数据结构、发布状态、正文、迁移数据或 Runtime 知识加载路径。
2. 模块版本更新至 `18.0.1.0.12`。在现有 `odoo18e_llm` 数据库执行 `test_version_display_name_uses_document_name_and_version_number` 定向测试，命令退出码为 0，目标测试被 Odoo 测试运行器启动；没有记录到该用例失败。测试同时覆盖发布后 Current Published Version Many2one 的可读显示及 Document 名称变化后的重新计算。
3. 重启现有 8091 Odoo 服务后，通过已登录真实浏览器重新打开 Contact Mapping 表单，Current Published Version 显示为 `Contact Mapping v1`。
4. 用户已明确验收 CC-01。以上定向修正和验证完成后，IP-CC-01 正式关闭。IP-CC-02 保持未实施状态。
