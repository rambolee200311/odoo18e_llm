# TV-PRIVATE-SKILL-01 / TV04 — IHR（CC Supplement 01）

日期：2026-12-10  
实施结果：环境配置 PASS；尚未执行 TV04 用户任务。  
关联契约：[CC-Supplement-01.md](CC-Supplement-01.md)

## 1. 实施内容

- 本地测试 Docker Compose 的 Odoo 服务使用启动参数 `--limit-time-real=1800`。
- 在补充契约落盘后，重启 Odoo 容器，使该设置在当前进程中重新生效。
- 未修改产品代码、Runtime、OpenAI Client、Skill、Mapping、Retriever、Prompt、Function Schema 或业务数据。
- 未修改用户 B 的身份、业务权限或 Skill 共享关系。
- 未调用模型、未创建新 Thread、未提交用户任务。

**操作顺序说明：** 本轮工作开始前，上一轮同一授权范围内已将该 Compose 参数预置并重建过容器；用户随后要求先记录补充契约。本次先落盘契约，之后再次显式重启并核验，因此以下结果是契约落盘后的重新生效检查。第一次预置没有提交任何用户任务，也没有覆盖既有证据。

## 2. 实际环境与核验结果

| 项目 | 实测值 |
|---|---|
| Compose 项目 | `bee-smart-ipcc03-l2` |
| Odoo 服务 / 容器 | `odoo` / `bee-smart-ipcc03-l2-odoo-1` |
| 镜像 | `local/beesmart-odoo:ubuntu24-python311-arm64` |
| 容器平台 | Ubuntu 24.04 ARM64，Python 3.11.18 |
| Odoo 入口 | `http://127.0.0.1:8070`，映射至容器 8069 |
| 测试数据库 | `odoo18e_llm`（复用现有测试数据库；未创建或复制数据库） |
| 数据库模块版本 | `wd_agent 18.0.1.0.26` |
| 实际 Odoo 命令 | `python3.11 /workspace/odoo-bin -c /tmp/odoo-ipcc03-l2.conf --limit-time-real=1800` |
| 实际有效 `limit_time_real` | `1800`，通过带相同 CLI 覆盖参数的 Odoo Shell 解析确认 |
| HTTP 状态 | `GET /web/login` 返回 `HTTP/1.1 200 OK` |
| 容器状态 | Odoo 服务处于 `Up` |

基础挂载配置 `/tmp/odoo-ipcc03-l2.conf` 中保留 `limit_time_real=120`；Compose 向服务进程提供的命令行覆盖值为 1800。无覆盖参数的独立 Shell 解析读取基础值 120；带相同 `--limit-time-real=1800` 参数的解析结果为 1800。常驻进程命令行确认同样带该覆盖参数，因此本次没有修改共享宿主机配置文件，也没有影响其他 Odoo 实例。

Odoo Shell 仅读取配置及 `ir.module.module` 版本信息，显式回滚该检查事务；没有写入业务记录。

## 3.1 测试账号登录准备

浏览器原来仍是用户 A 的会话。切换至 B 时，已有本机临时凭据未通过认证；只读查询确认 `tv-private-skill-b` 用户存在且启用。依照此前用户对 A/B 临时密码的明确授权，仅重置 B 的临时登录密码，并保存到本机权限为 0600 的 `/private/tmp/tv-private-skill-01-credentials.json`。没有改变 B 的用户 ID、访问组、业务权限或 Skill 共享关系。密码未输出，也未写入项目文档、任务输入或 Runtime 日志。随后使用真实登录表单成功进入 `/odoo`。真实任务仍将以用户 B 执行。

## 3. 执行及结果

1. `docker compose -f "BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml" ps --all`：执行通过，目标容器运行并绑定 `127.0.0.1:8070`。
2. Compose 有效配置检查：执行通过，Odoo 服务命令为 `--limit-time-real=1800`。
3. 检查常驻进程参数：执行通过，Odoo 进程以 `--limit-time-real=1800` 启动。
4. Odoo Shell 同参数解析：执行通过，输出 `effective_limit_time_real=1800`、`workers=0`、`db_name=odoo18e_llm`、`wd_agent_version=18.0.1.0.26`。
5. `curl -fsSI http://127.0.0.1:8070/web/login`：执行通过，返回 HTTP 200。

Docker Compose 配置位于项目本地忽略目录，Git 状态不会列出该文件；本次未改变 `.gitignore`，未强制跟踪配置文件。

## 5. IHR 结论

**环境实施 PASS，可以进入单次 TV04 验证。** Odoo 实时时限已经在当前 Docker 测试实例进程中生效。该环境检查只证明参数及服务可用，不代表模型任务已执行或业务内容正确。

下一步严格依照补充契约，用 B、GPT-6 Luna、Auto + Manual、仅手工选择共享给 B 的 A `My CMR` Skill、原始模板及原文任务，在新 Thread 提交一次。无论成功、失败、超时或中断，都形成单独 ATR；不重试。
