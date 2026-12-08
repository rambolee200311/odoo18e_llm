# BeeSmart Agent 产品验证通用规范

适用于 BeeSmart Agent 后续全部十项产品验证。

1. 仅使用 GPT-6 Luna，未经授权不得切换模型。
2. 使用真实 Odoo 数据库、真实 Agent Runtime 和真实浏览器。
3. Agent 自主理解任务、探索模型及字段、确定查询条件并调用 View Generator。
4. 使用现有 Business Mapping，不提供额外技术答案，不编写针对验证任务的专项逻辑。
5. 允许复用现有业务模型或持久化查询结果，通过 Odoo 原生 List View 交付。
6. 不将完整业务数据集传给大模型。
7. 不进行产品运行时业务数据正确性核对，业务结果由用户判断。
8. 不擅自重试、修改代码、Prompt、Mapping 或 Tool Schema，不增加功能及门禁。
9. 每次仅执行当前指定的验证任务，不自动进入下一项。
