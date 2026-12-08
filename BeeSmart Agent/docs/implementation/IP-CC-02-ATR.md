# IP-CC-02 — Acceptance and Test Record

| 属性 | 内容 |
|---|---|
| 基线 | IP-CC-02 v1.0 |
| 模块版本 | `18.0.1.0.13` |
| 数据库 | `odoo18e_llm` |
| 日期 | 2026-12-08 |
| 验证范围 | L1 自动化、L2 组件集成与真实 Odoo UI 结构检查 |
| 结论 | 技术验证及用户实施验收通过；IP-CC-02 正式关闭 |

## L1 自动化与 L2 集成验证

执行命令：

```text
./venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm -u wd_agent \
  --test-enable --test-tags /wd_agent --stop-after-init \
  --http-port=8092 --logfile=/private/tmp/ipcc02-final-test.log
```

结果：进程退出码 `0`；52 项测试启动，51 项通过，1 项既有 ACL 用例因数据库没有 `base.user_demo` 按测试定义跳过。无 IP-CC-02 用例失败或错误。首次测试尝试发现了测试夹具和断言命名问题，修正后最终完整套件通过。

新增及扩展验证覆盖：

- Auto、Manual、Auto + Manual、All 四种解析语义；Auto 无匹配保持空集合。
- Alias 与 `active_model` 匹配、多知识命中、稳定顺序及兼容泛订单分支。
- Manual 不被 Auto 规则二次过滤；Mapping 不反向展开 Skill；选中 Skill 后只加载其明确关联 Mapping，并对重复 Mapping 去重。
- 普通用户下未发布、不活跃或不存在的手选 ID 不注入，并生成可用诊断。
- 四个旧 Skill 元数据回填保留已有值、稳定去重并幂等；Package Skill 保持无推测元数据。
- 正文 hash、精确 Knowledge Block hash、规范 JSON Manifest hash，以及 Manifest 与捕获到的 Responses 输入一致。
- Message Savepoint 写入失败、Runtime logger 失败及两者同时失败后，首个 Responses 请求仍执行；当前事务可继续使用。
- 同一 Thread 后续 Message 继续使用既有 Conversation ID，同时各自记录不同 Message/Run Manifest。

自动化运行摘要和保留的用户界面截图见 [IP-CC-02 测试证据](evidence/IP-CC-02-test-summary.txt) 与 [Composer 手工模式截图](evidence/IP-CC-02-composer-manual-mode.png)。

## 数据库与迁移验证

- 通过 Odoo Apps UI 将 `wd_agent` 从 `18.0.1.0.12` 升级到 `18.0.1.0.13`，随后重启同一 8091 Odoo 服务。
- 在 `odoo18e_llm` 的 Odoo shell 中只读核对：模块状态为 installed、版本为 `18.0.1.0.13`；三个 Message 字段均已注册。
- post-migration 日志确认 `skill.inbound_order`、`skill.outbound_order`、`skill.project`、`skill.stock` 分别从对应 Mapping 补入 aliases/model_hints。
- Package Skill aliases/model_hints 仍为空；六份 Mapping、知识正文、版本和 Skill—Mapping 关系未被迁移更改。

## Odoo UI 验证

使用已登录真实 Odoo 浏览器重新打开 Agent Composer：四个模式均显示；Manual 与 Auto + Manual 显示可多选的 active/published Mapping/Skill；Auto 与 All 隐藏手工选择列表。Composer 已恢复为 Auto。未提交模型请求。

## 已知环境日志

当前 Odoo 启动日志仍出现 `Model column.filter.field.info has no table.`。该错误在本次变更前的 Odoo 运行日志中已经存在，测试进程仍完成全部 wd_agent 测试；不属于本 CC 的代码差异，本次未修改对应模块。另有现存 WorldDepot `@api.model create` 批量创建弃用警告。

## 未执行

未调用真实 GPT、未执行业务 PVT、未验证业务数据正确性；这些不属于 IP-CC-02 的 L1/L2 退出条件。
