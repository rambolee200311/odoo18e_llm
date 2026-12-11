# TV-OFFICE-01 Run 01 — 环境准备记录

日期：2026-12-10（Asia/Shanghai）  
状态：**环境部分核验；因产品源码基线冲突，尚未部署 `.18`、升级模块或提交任务。**

## 源码基线核查

执行 `git fetch origin main` 后，取得 GitHub `main` 提交 `cbefab5151a87211e324b4fe69dbf55157b66018`。该提交中的 `BeeSmart Agent/wd_agent/__manifest__.py` 版本为 **18.0.1.0.17**，不是本任务要求的 `.18`。

当前工作区的 `.18` 位于未提交改动中；相对 `origin/main`，`wd_agent` 有 8 个已修改文件，包括 Manifest、Runtime、Thread 与 UI 代码。当前目录还有其他未提交文件。为避免将工作区改动冒充 `main`，本次未从工作区复制模块，也未提交、推送或部署这些改动。

## AWS Ubuntu 测试环境

只读连接确认目标主机为 `ip-172-31-37-109`，Ubuntu 24.04 测试主机可达。当前已完成的检查：

| 检查项 | 结果 |
|---|---|
| rootless Podman | PASS；Podman 4.9.3，`rootless=true`，执行用户 `ubuntu` / UID 1000 |
| 已有 Worker 镜像 | PASS；`localhost/wd-agent-worker:18.0.1.0.15` 存在，Image ID `768293bff2657572f4d4b946ceaeed28c00c1a1c32c1266b3fa4c15e52f3044c` |
| Worker 冒烟执行 | PASS；在无业务数据、`--network=none`、只读容器文件系统、256 MB、1 CPU、64 PID 限制下执行临时 Python 脚本，完成 `start_result → write_rows → finish_result` 三次 JSONL RPC，退出码 0；Podman `--rm` 清理容器 |
| Odoo 测试服务 | 历史 PVT-08 记录服务为 `127.0.0.1:8091`、数据库 `odoo18e_llm`；本轮没有停止服务或触碰 8069 上的其他 Odoo 实例 |
| Odoo 实时版本与 Worker 参数 | 未核实；历史 PVT-08 记录为 `.17`，并记录 Worker 镜像及参数。实时 Odoo Shell 查询未能完成，不以历史证据冒充当前状态 |
| AWS 目标订单存在性 | 尚未在 AWS 实例确认；本地真实 Odoo UI 的只读筛选曾确认该单号有 1 条匹配记录 |

远端 Shell 第一次因缺少服务既有 `PYTHONPATH` 报 `ModuleNotFoundError: jwt`；补齐后 Registry 检查 90 秒未返回，已终止诊断并确认没有遗留 `odoo-bin shell` 进程。该过程没有停止或修改 Odoo 服务。

## 模板核查

原始模板 `/Users/lijianqiang/Downloads/CMR_A4_Template.xlsx` 存在且可读取；大小 9,167 bytes，工作表为 `CMR`，范围 `A1:X48`。没有修改原文件。

## 方法与范围

- 读取了项目 AGENTS.md、归档索引和三份最新架构方法论文档。依照智能与确定性分离原则，LLM 负责理解任务并设计处理脚本，ORM/Local Data Workspace/Python Worker/Odoo 负责本地确定性执行和交付。
- 遵守负向原则：不编写 CMR 专项生成器，不建设 Office/模板映射引擎，不把完整业务数据交给模型，不加入本地业务正确性核验。
- 本次授权只涉及环境同步、升级及配置；没有修改产品源码、Prompt、Mapping、Skill、工具契约、正式业务数据或原始模板。

## 阻断与下一步

用户要求部署当前 `main` 的 `18.0.1.0.18`，但实际抓取的 GitHub `main` 是 `.17`，`.18` 仅在当前未提交工作区。依照“不修改产品代码”及“同步当前 main”的边界，无法合法地从指定来源部署 `.18`。

因此本次没有传输模块、升级数据库、创建 Thread、上传附件或提交固定用户任务。需要先确定 `.18` 的权威来源：将 `.18` 发布到 GitHub `main` 后再部署，或明确授权部署当前工作区 `.18` 快照到独立测试实例。收到该确认后，继续完成模块升级、AWS ORM 订单核查、Odoo→Worker 配置确认及一次正式用户任务提交。本次尚未提交用户任务，后续首次提交仍是正式任务的第一次执行，不构成重试。
