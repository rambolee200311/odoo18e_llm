# IP-CC-03 — Acceptance and Test Record

| 属性 | 内容 |
|---|---|
| 基线 | IP-CC-03 v1.0 + 2026-12-08 L2 环境补充 |
| 模块版本 | `18.0.1.0.15` |
| 数据库 | `odoo18e_llm`（本机既有测试数据库） |
| 日期 | 2026-12-08 |
| 验证范围 | L1 自动化、Odoo UI 模块升级与只读版本核对；L2 未执行 |
| 结论 | L1 通过；L2 BLOCKED，IP-CC-03 尚未整体验收 |

## L1 自动化

命令：

```text
./venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm -u wd_agent \
  --test-enable --test-tags /wd_agent --stop-after-init \
  --http-port=8092 --logfile=/private/tmp/ipcc03-l1-final.log
```

最终运行结果：进程退出码 `0`；57 项测试启动，1 项既有 ACL 用例按测试定义跳过（缺少 `base.user_demo`），0 项失败、0 项测试错误。第一次运行发现新增 mock 针对不可变 Odoo recordset 实例；已改为 patch Registry 模型类并重跑整套模块测试。

新增 L1 覆盖：

- Linux Podman 固定参数数组、`--pull=never`、`--network=none`、只读根文件系统、无敏感宿主路径挂载及可选资源限额。
- Podman 子进程仅继承必要的 `PATH`、`LANG`、`HOME`、`XDG_RUNTIME_DIR`，不传递 API/数据库密钥或远端 Podman socket 环境变量。
- 非 root Odoo 服务用户、本地已准备镜像及正数原生容器超时的配置要求；无效配置明确失败。
- 预加载镜像存在性检查：缺少本地镜像时返回 `script_worker_image_unavailable`，不执行 pull。
- Worker 退出码和容器清理状态分离：成功退出且容器删除失败时保留完整结果并独立记录；无法确认成功退出或 Worker 非零退出时仍报告技术失败；失败路径清理异常不改写主失败结论。
- 现有 macOS Worker、Result Ref 隔离、分页/分批、结果完整性、Savepoint 回滚和 `create_view(result_ref)` 集成回归。

首轮与最终日志摘要见 [IP-CC-03 测试摘要](evidence/IP-CC-03-test-summary.txt)。日志还显示已有 Registry 诊断 `Model column.filter.field.info has no table.`，以及知识目录测试故意触发的唯一约束/锁超时 SQL 记录；最终测试进程退出码为 0，相关用例通过。既有 WorldDepot 字段参数警告未涉及本次代码。

## Odoo 升级核对

- 在真实 Odoo Apps UI 中刷新应用清单并执行 `wd_agent` Upgrade。
- Odoo shell 只读核对 `ir.module.module`：`state=installed`，`installed_version=18.0.1.0.15`，`latest_version=18.0.1.0.15`。
- 当前 8091 Odoo 服务已从工作区配置重启并保持运行，升级界面证据见 [模块升级截图](evidence/IP-CC-03-module-upgraded.png)。

## L2 嵌套 Ubuntu 集成验证

状态：**BLOCKED / 未执行**。

已确认本机无法执行首个探针：

- `docker` CLI：不可用。
- `podman` CLI：不可用。
- `/Applications/Docker.app`：不存在。
- Homebrew Docker cask 查询因系统目录锁文件权限限制失败；本次未尝试安装或改动系统环境。

因此没有 rootless Podman 实际运行证据，没有进行 Docker Desktop 内 Ubuntu 探针，没有构建 Worker 镜像、没有运行内层 Podman，也没有准备 Odoo/PostgreSQL 集成环境或恢复测试数据库副本。没有将本机 macOS fake/现有沙箱测试替代 L2 结论。后续如 Docker Desktop 可用，须先完成 IP-CC-03 v1.0 第 8.1 节最小探针；探针失败则停止 L2 环境扩展。

## 未执行

未调用真实 LLM、未执行 PVT-08 或其他 PVT、未进行 L3 用户任务及 L4 正式 Ubuntu 部署验收；业务数据由用户判断，未加入生产 Runtime 的业务校验器。
