# BeeSmart Agent 离线发布冻结记录

状态：**已验收冻结**  
冻结日期：2026-12-15（Asia/Shanghai）  
模块：`wd_agent 18.0.1.0.41`

## 已冻结交付物

| 类型 | 文件或基线 | 校验依据 |
|---|---|---|
| 最终离线包 | `dist/BeeSmart-Agent-18.0.1.0.41-linux-amd64-offline-final-r3-20261215.tar.gz` | SHA256 `b282c2914f331cf55ddfa3796fa208d670fa2a539dfaa5b791e9e6dbfdb6cf36`，大小 94,506,071 bytes |
| 模块源码 | 包内 `source/wd_agent/` | `version.json` 中源码树 SHA256：`dc16e51c4165e1b70b2b7c1f36b15f6898126e2060aae0b2a110782efc526be7`；包内 `SHA256SUMS.txt` 覆盖源码文件 |
| 来源提交 | `1bab8a2db10a5505dd1c3221ad6475e3294a66d4` | 构建记录标注工作树为 modified；该提交哈希仅表示构建时 HEAD，不代表干净提交包含全部包内源码 |
| 部署工具 | `deployment_tool.py`、`detect.sh`、`install.sh`、`verify.sh`、`rollback.sh`、`prepare.sh`、`nginx_site.py` | 文件级 SHA256 见同目录 `BeeSmart-Agent-Offline-Release-2026-12-15.SHA256SUMS` |
| 定向测试源码 | `test_deployment_tool.py` | 文件级 SHA256 见同目录清单；已验收结果为 29/29 |
| 验收报告 | `Offline-Package-Final-Acceptance-Report-2026-12-15.md` | 文件级 SHA256 见同目录清单 |
| 生产操作指南 | `BeeSmart-Agent-Production-Install-Operations-Guide.md` | 文件级 SHA256 见同目录清单 |

## 包内容和来源

- 16 个 CPython 3.12 Wheel、94 个 Ubuntu 24.04 amd64 Deb 及 Linux amd64 Worker Image。
- 最终包由生产基线包通过 `--repack --include-deployment-tools` 生成，实际耗时 2.591 秒。
- 最终包相对基线包的 111 个 Deb、Wheel、Worker 文件 SHA256 全部一致。
- 最终包归档 SHA256 与包内文件级 SHA256 清单均已验证。完整隔离安装、升级、运行和回滚结果见最终验收报告。

## 冻结清单

104 项文件级校验值列于 `BeeSmart-Agent-Offline-Release-2026-12-15.SHA256SUMS`，该清单自身的 SHA256 记录于同目录 `.sha256` 文件。包内 `SHA256SUMS.txt` 校验解包后的包文件；外部清单校验工作区中交付的离线包、源码文件、部署工具和报告。

本记录仅固定已验收文件及其来源信息，不表示创建了正式发布 Tag，也不授权连接或操作生产服务器。
