# AWS Run 05 部署与环境检查

## 目标实例隔离

- 主机：`3.79.7.8`，主机名 `ip-172-31-37-109`，Ubuntu 24.04。
- 专用测试实例配置：`/home/ubuntu/beesmart-cc03/odoo.conf`；数据库 `odoo18e_llm`；PostgreSQL `127.0.0.1:5555`；HTTP 端口 `8091`；数据目录 `/home/ubuntu/beesmart-cc03/data`。
- 部署前 8091 端口未被占用。Odoo Shell 已连接 `odoo18e_llm` 并读取已安装模块和 Knowledge Catalog 记录。
- 另一 Odoo 实例通过 `/www/wwwroot/odoo18ce/odoo.conf` 运行在 8069，数据库为 `ginlong`。该实例保持运行，未停止、升级或修改。没有创建或复制数据库。
- 专用测试实例以 PID `183495` 启动，监听 `127.0.0.1:8091`；原 8069 实例 PID `181611` 保持不变。
- 本地 SSH 转发仍保持运行：本地 SSH PID `15675`，本地 8091 转发到 AWS 测试实例 8091。

## 模块部署

- 部署模块：`wd_agent 18.0.1.0.17`。
- 测试 Addons 路径：`/home/ubuntu/beesmart-cc03/addons/wd_agent`。
- 部署前备份：`/home/ubuntu/beesmart-cc03/upgrade-backups/wd_agent-18.0.1.0.16-before-run05`。
- 模块升级使用专用配置和数据库执行 `-u wd_agent --stop-after-init --no-http`，退出码为 0；数据库回报 `installed_version=latest_version=18.0.1.0.17`。
- 环境使用既有依赖目录 `/home/ubuntu/beesmart-cc03/python-lib` 作为 `PYTHONPATH`。不设置此路径时，Odoo Registry 会因已安装的 `onlyoffice_odoo` 找不到 `jwt` 而无法加载。本次使用现有依赖目录，没有安装新依赖，也没有修改产品代码。
- 升级日志：[module-upgrade.log](module-upgrade.log)。
- 升级日志中存在与本次无关的 Registry 错误：`column.filter.field.info` 模型没有表；另有其他模块字段参数告警。Registry 仍成功加载，Agent 路由可用。本次未修改或归因该错误。

## Runtime 调用前检查

- 模型配置：`gpt-6-luna`。仅以布尔值确认 API Key 已配置，没有读取或记录密钥内容。
- `_tool_definitions(include_ci=False)` 实际暴露三个 View Function：`create_model_view`、`create_recordset_view`、`create_dataset_view`；旧 `create_view` 不存在。
- 使用真实 Odoo UI 和本地 SSH 隧道提交本次唯一任务。

## Catalog 版本发布记录

五份 Skill 文件已复制并逐一核对 SHA-256。首次在 Odoo Shell 中调用 Knowledge Catalog 的 `action_create_draft` 和 `action_publish` 后，未提交 Shell 事务，因此这些修改回滚。Run 05 Manifest 记录了本次实际使用的旧版本。

Run 完成后，重新使用相同的 Catalog 创建草稿和发布动作，并显式执行 `env.cr.commit()`；随后在新的 Odoo Shell 会话中读取，确认新版本已持久化且旧版本处于 History。详见 [catalog-publication.json](catalog-publication.json)。该补正不会改变本轮 Manifest 或已经发送给模型的内容，也没有重跑任务。

## List View 链接

- View Generator 返回：`/odoo/action-1203`。
- 已通过真实 Odoo 浏览器打开 `http://127.0.0.1:8091/odoo/action-1203`，页面加载为生成的 `product.product` List View。
- 专用 8091 实例和本地 SSH 隧道保持运行，供用户检查结果。8069 上的 `ginlong` 实例保持原样。
