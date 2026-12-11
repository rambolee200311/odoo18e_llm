# TV02 OnlyOffice 临时联调配置

- 变更前 `onlyoffice_connector.doc_server_odoo_url`: `http://172.31.36.66:8069/`
- 临时值：`https://impish-handgrip-consuming.ngrok-free.dev/`
- 用途：让远程 ONLYOFFICE Document Server 在当前本地测试附件预览验证期间访问 Docker Odoo 8070。
- 验证后必须恢复变更前值，并关闭本次 ngrok 隧道。
- 不记录任何 API Key、JWT Secret 或用户密码。

- 恢复结果（2026-12-10）：已恢复并读回 `http://172.31.36.66:8069/`；ngrok 会话已退出。
