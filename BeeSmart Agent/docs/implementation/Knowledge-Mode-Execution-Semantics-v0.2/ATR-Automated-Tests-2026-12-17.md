# Knowledge Mode 执行语义优化 v0.2 — 自动化测试报告

**日期：** 2026-12-17  
**结果：** 定向 L1/L2 通过

## 执行记录

在本地 Docker Odoo 环境、数据库 `odoo18e_llm` 执行定向 `TestWdAgentRuntimeKnowledge`：

```sh
docker compose -f 'BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent --test-enable \
  --test-tags /wd_agent:TestWdAgentRuntimeKnowledge \
  --stop-after-init --http-port=8092
```

最终运行记录：`/tmp/beesmart-knowledge-mode-tests-20261217-run3.log`，进程退出码 `0`；25 项测试全部启动，未出现测试 `FAIL` 或测试 `ERROR`。

另对变更的 Python 文件执行 `py_compile`，编译通过。

## 覆盖内容

- Manifest 中直接手选 Skill 与关联 Mapping 的区块分离、标记和来源保留。
- Manual 与 Auto + Manual 在 Responses 请求中使用同一个指定 Skill Instructions 常量，且只注入一次。
- 多个用户指定 Skill 的实质冲突交由用户决定，不按 Skill 顺序自动选择；没有新增冲突检测器。
- Auto 与 All 保持参考知识语义；Manual 未选 Skill 时不声称有用户指定指导。
- Runtime 捕获请求中的 Instructions 与知识区块结构、Hash 持久化及现有行为回归。

## 测试过程记录

首轮定向运行发现两项测试断言/fixture 与重组后的区块文本不一致。仅修订相应测试断言和 fixture 后，最终运行通过；没有因该过程改变产品权限、知识解析或业务逻辑。

最终运行的 Odoo 初始化日志仍包含既有环境记录 `Model column.filter.field.info has no table.`，以及依赖模块的 Python 弃用警告。它们未导致目标测试失败或非零退出码，未在本次范围内处理。

未运行全量模块测试；未调用真实模型作为组件测试。真实模型工作流单独记录于 [真实任务对比报告](Real-Manual-Task-Comparison-2026-12-17.md)。
