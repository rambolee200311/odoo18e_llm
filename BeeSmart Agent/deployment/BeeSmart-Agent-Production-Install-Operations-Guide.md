# BeeSmart Agent 18.0.1.0.60 离线部署操作说明

正式部署方式为已构建的 Linux amd64 离线安装包。此说明只提供发布操作步骤；本次交付没有在生产环境安装或升级。

## 制品

- 安装包：[BeeSmart-Agent-18.0.1.0.60-linux-amd64-offline.tar.gz](dist/BeeSmart-Agent-18.0.1.0.60-linux-amd64-offline.tar.gz)
  - SHA-256：`603a8c84f2d28575d24d1ed04295f09abc023db2989fab71608fb34acdb0426f`
- Knowledge Transfer 包：[BeeSmart-Agent-18.0.1.0.60-Mappings-Knowledge-Transfer.zip](dist/BeeSmart-Agent-18.0.1.0.60-Mappings-Knowledge-Transfer.zip)
  - SHA-256：`5b5f0a4bdc543125038f698d70bb95a1ba14a2451d6ebbcafd750d5dad208eef`

## 首次安装

1. 将离线 `.tar.gz` 传到目标 Ubuntu 24.04 amd64 主机，按制品 SHA-256 校验后解压。
2. 进入 `package/`，执行 `sudo ./detect.sh`；确认 `DEPLOYMENT_PREFLIGHT=READY`。
3. 通过现有 Odoo 服务管理界面停止目标实例，先查看安装计划，再应用：

   ```sh
   sudo ./install.sh
   sudo ./install.sh --apply
   ```

   默认保留完整备份及安装器的既有检查。按提示输入确认文本。
4. 启动目标 Odoo 实例，执行 `sudo ./verify.sh`。

全新安装的 `wd_agent` post-init hook 会从安装包中的 Mapping Markdown 创建并发布静态 Knowledge Catalog 记录，不需要再导入 Mapping ZIP。

## 已有系统升级

1. 上传并校验 `.60` 离线包，按目标主机既有流程解压到新目录。
2. 在包目录执行 `sudo ./detect.sh`，然后审阅差异计划：

   ```sh
   sudo ./install.sh --upgrade
   ```

3. 通过现有 Odoo 服务管理界面停止目标实例，默认备份并执行升级：

   ```sh
   sudo ./install.sh --upgrade --apply
   ```

   显式使用 `--upgrade --skip-backup --apply` 会跳过完整备份并失去安装器脚本回滚能力，失败时须从外部实例镜像及其数据卷恢复。相同版本且组件无变化时，升级器跳过组件、备份和重启。
4. 启动目标 Odoo，运行 `sudo ./verify.sh`。
5. 模块升级不会重新运行 post-init hook。要发布本次更新的三个 Mapping，管理员在 Odoo **Knowledge Transfer** 中上传 Knowledge ZIP，依次执行 **Preview → Import as Drafts → Confirm and Publish**；检查三个 Mapping 均成功发布后，升级流程才算包含 Mapping 知识更新。

## Knowledge ZIP 内容

ZIP 仅包含以下三个公共 Business Mapping：`mapping.inbound_order`、`mapping.outbound_order`、`mapping.stock`。ZIP 用现有 Knowledge Transfer v1 manifest 与对象路径格式生成，导入后仍先形成 Draft，须由管理员审核及发布。导入不会启用任何 Business API。

包内校验命令：

```sh
sudo ./verify.sh --checksums-only
```

升级及人工确认期间不应将未校验的 `.tar.gz` 或 Knowledge ZIP 用于生产环境。
