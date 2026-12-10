# Office 附件预览配置说明

日期：2026-12-10
适用范围：本机开发与测试环境
本文件不记录密码、JWT 密钥或接口密钥（API Key）。

## Odoo 与 Document Server 地址

本机 Odoo 运行在 Docker 中，地址为 `http://127.0.0.1:8070/`；ONLYOFFICE Docs 使用现有外部文档服务器 `https://office.beesmartsys.eu/`。

| 设置界面名称 | 配置键 | 测试值及最终状态 | 含义 |
|---|---|---|---|
| ONLYOFFICE Docs 地址（ONLYOFFICE Docs address） | `doc_server_public_url` | `https://office.beesmartsys.eu/` | Odoo 和预览页面访问的外部文档服务器地址。 |
| 服务器内部请求使用的 Odoo 地址（ONLYOFFICE Docs address for internal requests from the server） | `doc_server_odoo_url` | 测试期间为临时 ngrok HTTPS 地址；测试结束后恢复为测试前的 `http://172.31.36.66:8069/` | 外部文档服务器回连 Odoo 获取签名附件内容时使用的 Odoo 根地址。此项不是文档服务器地址。 |
| ONLYOFFICE Docs 内部请求使用的服务器地址（Server address for internal requests from ONLYOFFICE Docs） | `doc_server_inner_url` | `https://office.beesmartsys.eu/` | Odoo 向外部文档服务器发起内部或服务器间请求时使用的地址。 |

现有外部文档服务器位于本机 Docker 网络之外，因此它不能通过 `127.0.0.1` 或仅容器内可解析的主机名访问本机 Odoo。本次本地联调时，`doc_server_odoo_url` 临时使用 ngrok HTTPS 地址。测试结束后，已通过 Odoo 设置界面恢复该地址，并停止 ngrok。临时地址不应作为稳定配置使用。

后续若要在本机继续验证预览，管理员需把 `doc_server_odoo_url` 临时设置为外部文档服务器可访问的 HTTPS Odoo 地址，并运行临时隧道。生产环境应配置稳定、可由生产文档服务器访问的 Odoo HTTPS 地址；生产部署不得依赖 ngrok。

## 已验证的服务

- Docker Odoo 容器：`bee-smart-ipcc03-l2-odoo-1`，宿主端口 `127.0.0.1:8070`。
- 数据库：沿用现有 `odoo18e_llm`；没有创建或复制数据库。
- 从 Odoo 容器访问现有外部文档服务器健康检查接口，返回 HTTP 200 和 `true`。
- 隧道运行期间，外部文档服务器成功访问附件内容路由；所有者请求返回 HTTP 200，正常登录的非所有者请求被拒绝并返回 HTTP 403。
- 验证结束后，已恢复原有 Odoo 地址配置并停止 ngrok。临时公网地址现已失效。

## 安全及生产环境说明

- ONLYOFFICE JWT 密钥仍保存在 Odoo 原有的受保护设置字段中，本说明不记录该值。
- Agent 预览使用 `mode=view`、`permissions.edit=false`、既有签名用户令牌及附件读取权限检查。
- 本次没有修改生产 Document Server、生产地址、Odoo 凭据或 JWT 配置。
