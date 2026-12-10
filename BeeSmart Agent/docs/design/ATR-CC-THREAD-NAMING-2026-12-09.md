# ATR — CC-THREAD-NAMING 自动化与组件集成测试记录

| 项目 | 记录 |
|---|---|
| 日期 | 2026-12-09 |
| 环境 | 本地 Docker Odoo 18 CE；Python 3.11；数据库 `odoo18e_llm` |
| 模块 | `wd_agent` 18.0.1.0.18 |
| 最终结果 | 定向测试命令退出码 0；10 个测试用例启动，无该测试类失败/异常 |

## 执行命令

在 `BeeSmart Agent/dev-env/ipcc03-l2` 目录使用既有 Compose Odoo 服务镜像执行模块升级和定向测试；先停止常驻 Odoo，命令退出时通过 Shell `trap` 恢复：

```sh
docker compose stop odoo
trap 'docker compose up -d odoo >/dev/null' EXIT
docker compose run --rm --no-deps odoo \
  -d odoo18e_llm -u wd_agent \
  --test-enable --test-tags /wd_agent:TestWdAgentThreadNaming \
  --stop-after-init --http-port=8092
```

## 覆盖结果

以下 10 项由 `wd_agent/tests/test_thread_naming.py` 定向运行：

1. 默认名称及 `pending` 初始化。
2. 自动名称、空标题后的 `attempted` 终态及后续不再覆盖。
3. 手工命名后自动命名不会覆盖。
4. 用户手工把名称改回默认文本时仍保持 `manual`。
5. 客户端不能直接设置 `title_state`。
6. 同一 Responses 链路内取到标题，续调 Instructions 一致，Function/Responses 计数不因标题增加，用户文本移除标记。
7. 标记跨多个文本增量时能正确剥离。
8. 普通文本和不完整标记不会被解析器丢弃。
9. 另一个内部非管理员用户不能写入该 Thread；测试复用数据库现有用户，若环境没有该用户则跳过此条件用例。
10. 标题保存失败不阻断普通任务完成。

## 环境及非本 CC 日志

- 两次早期执行因测试夹具错误而失败：共享数据库没有 `base.user_demo`；新建测试用户又触发自定义 `res_partner.autopost_bills` 必填约束。修正后夹具复用现有内部非管理员账号，不再创建用户记录。该失败不涉及产品实现。
- 最终测试日志有现存 Registry 错误行 `Model column.filter.field.info has no table` 和 worlddepot deprecation warnings；测试类已运行完毕，最终进程退出码为 0，无该测试类失败/异常。
- Python `py_compile`、JavaScript `node --check`、OWL XML 解析及 `git diff --check` 均通过。
- 模块升级后 Docker Odoo 恢复运行，真实 UI 可访问 `http://127.0.0.1:8070/odoo`。8091 SSH 隧道未操作。
