# Agent Composer Business Skills 分组 UI 验证报告

日期：2026-12-10  
范围：仅调整 Composer 的 Business Skills 分组呈现；不修改知识选择语义、权限、Runtime、数据模型或 Manifest；本项不调用 LLM。

## 实现

- 按 `My Skills`、`Shared Skills`、`Public Skills` 顺序分组；每组只显示对应的 Private owner / shared Private / Public Skill。
- 空分组隐藏。
- 保留原有复选框、选中状态和多选事件处理，四种知识选择模式均保留。
- 名称显示使用 Skill 名称本身，不再追加 `(Private)` 等类型标签。
- 变更范围为 `wd_agent_action.js`、`wd_agent_action.xml`、`wd_agent_action.scss` 三个 Composer 前端文件。

## 真实 UI 验证

- A 用户的真实 Odoo Composer：Manual 模式显示本人 Skill 与 Public Skills；无 Shared Skill 时 Shared 分组不显示。
- B 用户的真实 Odoo Composer：Manual 模式显示本人 `My CMR`、共享来的同名 `My CMR` 和 Public Skills，分组顺序正确；复选框仍可见，名称后没有类型标签；在 A 的 Manual UI 中同时勾选本人 Skill 与一个 Public Skill 后，两项均保持选中，再取消新增勾选恢复原状态，确认多选可用。
- 复核四种模式：Auto、All 隐藏手工选择列表；Manual、Auto + Manual 显示列表。四个模式选项仍可见。验证中只切换 UI 控件，没有点击 Send。
- UI 切换没有产生 LLM 请求。
- 初次实现曾错误使用未注册的 `user` 服务，真实页面报 OwlError；已改为 Odoo 导出的 `user` 对象，当前页面加载正常。此问题已最小修复。
- 定向静态检查通过：JavaScript 模块语法检查、XML well-formed 检查、三文件 `git diff --check`。

## 截图

- B 用户三组同时显示：[skills-grouped-ui-both-private.png](skills-grouped-ui-both-private.png)
- A 用户空 Shared 组隐藏：[composer-grouping-a-final.png](composer-grouping-a-final.png)
- 同名私有 Skill 列表：[my-skills-list-b.png](my-skills-list-b.png)

## 结论

Composer 分组展示及空组隐藏通过真实 UI 验证。没有进行知识选择、权限、Runtime 或 Manifest 的语义改动；未调用 LLM。
