# BeeSmart Agent Knowledge Management Guide

| 项目 | 状态 |
|---|---|
| 适用角色 | 普通用户、Private Skill 所有者、系统管理员 |
| 适用范围 | 当前 Knowledge Catalog、Skill 生命周期及 Public Knowledge 文件导入/导出 |
| 当前代码候选 | `wd_agent 18.0.1.0.41`；CC-BSA-KEI-01 关闭提交 `1bab8a2`，尚未选为正式 Release Candidate |
| UI 验证状态 | CC-BSA-KEI-01 已关闭：本地双库单项/批量导出 ZIP 已检查；目标导入/发布由用户完成并核实持久化状态；历史恢复及普通用户知识包操作可见性已核验 |

## 1. 用户可以做什么

- 普通内部用户通过 My Skills 创建和维护自己拥有的 Private Skill；可编辑草稿、发布版本并按现有分享规则向其他内部用户共享。
- 共享用户只能读取和使用被分享的已发布 Skill，不能编辑所有者的内容。
- 系统管理员通过 Knowledge Catalog 管理全局 Public Skill、Business Mapping 与版本，并使用知识包文件在独立 Odoo 数据库之间发布 Public Knowledge。
- Skill、Mapping、共享和知识 Manifest 不会授予业务数据权限；业务读写仍按 Agent 授权及当前用户 Odoo ACL/Record Rules 或可信 Business API 契约执行。

## 2. 发布 Public Knowledge 文件

知识包由 Public Skill 和 Business Mapping 组成，可独立于程序发布。知识的开发和验证在开发环境完成，正式环境只通过经过检查的知识 ZIP 导入和发布；不要在正式环境直接开发知识，也不要通过 Git 提交、模块升级或数据库迁移搬运 Public Knowledge。源环境和目标环境必须分别打开其 Knowledge Catalog。

### 环境间发布规范

1. **开发环境建设与测试：** 在开发环境创建、编辑并验证 Public Skill 和 Business Mapping。确认引用关系和内容后，在开发环境发布待分发版本；导出只包含当前已发布版本。
2. **导出发布包：** 使用管理员 Knowledge Catalog 导出单项或批量知识。检查对象清单、关联 Mapping、manifest、内容 Hash 和版本来源信息。把 ZIP 作为受控发布工件交给目标环境管理员；不要求两套数据库的 Record ID 或版本号相同。
3. **正式环境导入：** 由正式环境系统管理员上传该 ZIP，先执行验证/预览并检查逐项结果，再导入为 Draft。核对新增、更新、跳过、失败和引用关系。
4. **正式环境发布：** 管理员确认 Draft 与依赖正确后，显式发布。导入本身不会自动发布；已有当前版本在确认发布前保持不变。目标环境使用本地版本编号，并保留历史版本。
5. **发布记录与回退：** 留存所使用的 ZIP、来源环境/来源版本、目标发布结果及目标版本号。需要回退时在目标 Knowledge Catalog 使用 History/Restore；恢复 Skill 不会自动回退所关联 Mapping 的当前发布版本。

CC-BSA-KEI-01 在两套本地隔离数据库完成验收；没有连接正式环境。上述流程是产品操作规范，不表示已完成正式环境部署或真实生产发布。

### 导出

1. 以 Odoo 系统管理员进入 BeeSmart Agent > Knowledge Catalog。
2. 在列表勾选一项或多项 Public Skill、Business Mapping。
3. 打开 Actions，选择 Export Knowledge Package。
4. 检查导出向导中的选中对象和文件名。导出只取各对象当前已发布版本；Skill 会自动包含其版本关联的当前已发布 Public Mapping，重复 Mapping 按 code 去重。
5. 选择 Download ZIP，将文件交付给目标环境管理员。

ZIP 包含 Markdown 和 `manifest.json`；用知识 code 匹配对象，不使用源数据库记录 ID。来源版本号仅供追溯，目标数据库采用自身的版本编号。

### 导入、预览及发布

1. 在目标数据库以系统管理员进入 Knowledge Catalog > Actions > Import Knowledge Package。
2. 上传受信任的知识 ZIP。
3. 选择 Validate and Preview。此步只检查包，不修改 Catalog；检查逐项状态、知识 code、Mapping 依赖和失败原因。
4. 确认新增、更新、跳过及失败明细后，选择 Import as Drafts。现有发布版本保持当前状态。
5. 检查草稿及依赖结果，选择 Confirm and Publish 显式发布成功且依赖满足的 Draft。系统按 Mapping 在前、Skill 在后的顺序处理，并保留历史版本。
6. 对已导入知识使用现有版本列表、比较和 Restore 功能。Restore 激活目标环境的历史版本，不会将被引用 Mapping 的当前发布版本一起回退。

内容、业务元数据或引用关系不同会创建本地新 Draft；相同语义内容会跳过。比较范围不包含来源版本号、导出时间或数据库 ID。历史版本无元数据快照时保持原样，不补写推测值。

## 3. 不会随知识包传递的资料

Knowledge ZIP 不包含 Private Skill、所有权、共享关系、Odoo ACL/Record Rules、Agent Object/API Access、业务记录或预算。导入操作不会创建或扩大这些授权。

## 4. 常见情况

| 情况 | 处理方式 |
|---|---|
| 相同 code 已存在且内容相同 | 预览显示跳过，不重复创建版本。 |
| 相同 code 内容或引用已变化 | 创建新 Draft；确认后发布，之前的版本保留。 |
| code 已被不同类型或 Private 对象占用 | 报告失败，不重用该对象。 |
| ZIP 文件、Hash 或 Mapping 引用无效 | 在预览中查看对象错误；修正源知识包后再导入。 |
| Skill 依赖 Mapping 未成功发布 | 该 Skill 不发布；先处理 Mapping 状态，再执行管理员确认发布。 |
| 目标环境显示版本号不同于源环境 | 正常；源版本号用于来源追溯，目标使用本地编号序列。 |

## 5. 验证状态和证据

CC-BSA-KEI-01 的自动化和集成测试通过了新建、更新、重复导入、显式发布、历史恢复、跨知识引用和授权/共享数据不变等模型路径。测试在两套本地数据库分别升级模块。

源 UI 已完成单项和批量 ZIP 下载并检查内容。用户在目标 UI 完成上传、校验/预览、导入 Draft 和发布；目标知识记录的发布状态及来源版本信息已核实。历史版本 Restore 由验收操作员在目标 UI 执行并验证。普通用户在 Knowledge Catalog 看不到专用 **Import Knowledge Package** / **Export Knowledge Package** 操作；通用 Odoo **Import records** / **Export All** 仍可见，不属于本知识包功能。详细限制和每个 UI 步骤的证据归属见 [CC-BSA-KEI-01 UI 执行报告](../implementation/CC-BSA-KEI-01/evidence/UI-Execution-Report.md)及[最终验收报告](../implementation/CC-BSA-KEI-01/Final-Acceptance-Report.md)。本次未连接正式环境。
