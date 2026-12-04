# Office Engine M2 部署与测试环境说明

版本：1.0
适用：Odoo 18 CE / Office Engine M2 Route B（CC-07、CC-08、CC-09 已验收实现）
状态：部署说明；不代表生产发布授权

## 1. 已核实的项目基线

| 项目 | 已核实基线 |
|---|---|
| Odoo | 仓库内 Odoo Server 18.0；入口为仓库根目录 odoo-bin |
| Python | 当前项目虚拟环境 Python 3.11.9 |
| Addons 路径 | Odoo 自带 addons、mymodules、mymodules/odoo-llm、mymodules/queue；目标配置必须包含实际目录 |
| 数据库 | Odoo 配置文件指定 PostgreSQL；仓库开发配置使用 odoo18ce。服务版本、连接端点与认证由环境管理员核验 |
| 模块 | office_engine_m2 manifest 18.0.26.0.22；office_engine_odoo manifest 18.0.1.4.2 |
| Route B | OpenAI Responses API + Hosted Code Interpreter；执行容器由 OpenAI 托管，不在 Odoo 主机运行模型生成的代码 |
| 接受范围 | CC-07 普通 XLSX Route B、CC-08 定向回归、CC-09 无源 XLSX 创建和同 Thread 后续编辑；不代表复杂 Excel 全保真或生产部署已批准 |

仓库当前工作区有未提交改动和本地证据文件，不能直接作为发布包。部署使用负责人批准的代码提交或归档；不得清理或覆盖既有工作区内容。

## 2. 模块依赖与安装顺序

Odoo 按 manifest 自动解析依赖。推荐安装叶子模块 office_engine_m2，由 Odoo 安装依赖，不要绕过依赖关系。

关键依赖顺序：

1. Odoo 基础模块：base、mail、web。
2. LLM 基础：llm。
3. Tool、Thread、Assistant：llm_tool、llm_thread、llm_assistant。
4. OpenAI 集成：llm_training、llm_openai；llm_training 依赖 web_json_editor。
5. 附件/请求持久化：office_engine_odoo。
6. Office 编排：office_engine_m2。

实际 Addons 路径至少包含：

- 仓库 addons 与 odoo/addons。
- mymodules。
- mymodules/odoo-llm，其中包含 llm、llm_tool、llm_thread、llm_assistant、llm_training、llm_openai 和 web_json_editor。
- 如环境其他业务使用 queue_job，再包含 mymodules/queue。

queue_job 不是 Office Engine M2 的 manifest 依赖，不要仅为 M2 安装它。

## 3. Python 依赖安装

### 3.1 首次创建虚拟环境

系统 Python、PostgreSQL 服务、Odoo 配置和目标数据库由测试环境管理员准备。以下命令从仓库根目录执行：

    cd /Users/lijianqiang/Documents/odoo18_global_search
    python3.11 -m venv venv
    venv/bin/python -m pip install --upgrade pip
    venv/bin/python -m pip install -r requirements.txt
    venv/bin/python -m pip install -r requirements-office-engine.txt
    venv/bin/python -m pip check
    venv/bin/python ./odoo-bin --version

根 requirements.txt 对 Python 3.11 锁定 openpyxl 3.0.9、xlrd 1.2.0；office_core/requirements.txt 明确要求 openpyxl 3.1.5、xlrd 2.0.1。Office 专用文件在 Odoo 基础依赖之后安装，按经过本项目验证的 Office 版本覆盖这两项。不要将两个文件合并成冲突约束一次解析。

### 3.2 已有虚拟环境

不要重建或清理现有 venv。记录原环境后，应用专用依赖并检查冲突：

    cd /Users/lijianqiang/Documents/odoo18_global_search
    venv/bin/python --version
    venv/bin/python -m pip freeze
    venv/bin/python -m pip install -r requirements-office-engine.txt
    venv/bin/python -m pip check

如果更新 Odoo 基础 requirements，应在维护窗口内按该 Odoo 分支的流程更新，再应用 Office 专用清单和完整验证。不得在运行中的服务处理请求时升级 Python 包。

### 3.3 测试主机依赖

测试依赖不要安装到仅运行 Odoo 的主机：

    venv/bin/python -m pip install -r requirements-test.txt
    venv/bin/python -m pip install -r mymodules/office_mapping_verify/requirements-test.txt
    venv/bin/python -m playwright install chromium

pytest、pytest-playwright、Playwright、coverage 属于测试层。Playwright 浏览器二进制独立下载；它与 Hosted Code Interpreter 无关。

## 4. 首次安装与已有环境升级

### 4.1 首次安装

先由管理员确认 Odoo 配置、数据库及 addons_path。仓库开发配置指向非生产库 odoo18ce；目标库不同则先将下例变量改为实际非生产库名。

    cd /Users/lijianqiang/Documents/odoo18_global_search
    export ODOO_CONFIG="$PWD/odoo.conf"
    export ODOO_DB=odoo18ce
    venv/bin/python ./odoo-bin -c "$ODOO_CONFIG" -d "$ODOO_DB" -i office_engine_m2 --stop-after-init

Odoo 根据 manifest 自动安装 office_engine_odoo、llm_openai、llm_assistant、llm_tool 及其依赖。成功后由实际服务管理器启动常驻 Odoo。

### 4.2 已安装环境升级

模块升级会执行数据和模型更新。维护前先停止指向目标数据库的 Odoo 服务，并备份数据库和同一时间点的 Odoo filestore。不要让第二个 Odoo 进程与常驻服务同时升级一个数据库。

    cd /Users/lijianqiang/Documents/odoo18_global_search
    export ODOO_CONFIG="$PWD/odoo.conf"
    export ODOO_DB=odoo18ce
    venv/bin/python ./odoo-bin -c "$ODOO_CONFIG" -d "$ODOO_DB" -u office_engine_odoo,office_engine_m2 --stop-after-init

仅在退出码为 0 且日志明确记录升级完成后启动服务。若发布含其他 Addon 的 manifest、模型或数据变更，只将确有变更的模块加入 -u；不要无差别升级所有模块。

## 5. Provider、Agent 与 Tool 配置

### 5.1 服务端开关和资源限制

edit_orchestrator.py 从受信任的 Odoo 进程配置读取 Route B Provider 开关，不接受 Agent Tool 参数覆盖。代码缺省为关闭。配置位于部署配置文件的 [options] 下；修改配置后必须重启对应 Odoo 进程。审计时仓库根目录 odoo.conf 的本机测试值为 True、4096、120 秒、1g；该文件可能包含认证信息，不应复制或作为生产默认配置。

    [options]
    office_engine_m2_external_provider_dispatch_enabled = False
    office_engine_m2_provider_max_output_tokens = 4096
    office_engine_m2_provider_timeout_seconds = 120
    office_engine_m2_provider_memory_limit = 1g

4096、120 秒、1g 是本仓库当前测试配置的参考值，不是账单硬上限。仅在数据处理授权、模型/账户能力和预算已批准时，管理员才可将开关设为 True。普通用户或 Agent 不能从 Odoo 聊天界面打开此开关。

Hosted Code Interpreter 当前允许的远端内存档位为 1g、4g、16g、64g。Adapter 的输入和输出上限为 32 MiB，并限制 OOXML 包条目数和解压大小。修改这些策略不是常规部署操作。

### 5.2 OpenAI Provider 与模型

具有 LLM Provider 管理权限的环境管理员：

1. 打开 LLM → Configuration → Providers，创建或检查 service 为 OpenAI 的 Provider。
2. 在密码保护的 API Key 字段配置组织批准的凭证；不得将密钥放入 Prompt、日志、仓库或报告。
3. 在 Provider 的 Models 区域配置模型，并确保该模型可被目标 Thread 使用。
4. Route B 从 Thread 绑定的模型/Provider 读取配置，不静默切换模型。账户与模型必须实际支持 Responses API Hosted Code Interpreter 和文件输出。
5. CC-07/CC-09 的 HVR 使用过 gpt-5.6-luna；这只是项目验证参考，不保证其他账户可用。

Provider Key 存在 Odoo llm.provider 记录中，数据库备份和访问控制也必须保护它。界面不得回显密钥。真实 API 验证、用量和账单由管理员按账户策略安排。

### 5.3 Agent、Thread 和 Tool

- 唯一 Office 文件生命周期 Tool 为 office，支持 create、edit、accept、reject、finalize。
- Odoo 查询由独立 odoo_record_retriever 执行，按当前用户 ORM 权限只读查询。
- Route B Thread 需要能调用 office；有 Odoo 取数时也要能调用 Retriever。当前代码会在识别 Office 上传/无源 XLSX 请求或现存 Office Session 后绑定现有 Tools；服务端仍核实用户与 Thread 所有权。
- 后续编辑基于服务端 Accepted Current 的真实附件字节。Agent 不传入版本指针、SHA 或 API 凭证。
- 无源 create 在技术完整性检查后直接登记 V1/Current 并交付；已有文件 edit 仍先生成 Candidate，Accept 才推进 Current，Reject 不推进。
- 若 Thread 的工具选择器未显示所需 Tool，检查 Addon 安装、Tool 活动状态及 Thread 绑定，不要用 Prompt 要求 Agent 绕过工具。

## 6. 权限与数据外发边界

1. 用户使用现有 Odoo 内部用户、Discuss/LLM Thread 和业务模型权限。Retriever 不以 sudo 提升数据读取权限。
2. Office Session、Workbook Version、Document Request 使用 owner/company Record Rules；以实际业务用户测试，不能只以 Administrator 验收。
3. 附件保持私有并绑定当前 Thread；下载经 Odoo 附件访问控制。
4. Office Usage Operator 仅用于 Usage 记录读取，不是 Office 文件操作的通用授权组。
5. Provider 开关为服务端调度开关，不替代数据外发授权。OpenAI Hosted Code Interpreter 在云端处理；本地 Odoo 通过 SDK 发送获准文件/上下文并接收输出。当前 Adapter 禁止 Code Interpreter 容器网络访问，但输入仍会离开 Odoo 主机。

## 7. 服务重启与运行核验

仓库未定义通用 systemd unit 或 launchd label；管理员须提供实际服务管理器及服务名称。配置、依赖、模块或 Python 代码更新后，按该环境服务管理器重启 Odoo。不要在不确认进程归属时直接 kill。

开发环境可在项目根目录前台运行：

    cd /Users/lijianqiang/Documents/odoo18_global_search
    venv/bin/python ./odoo-bin -c "$PWD/odoo.conf"

只读本地版本检查：

    venv/bin/python ./odoo-bin --version
    venv/bin/python -m pip check
    venv/bin/python - <<'PY'
    from importlib.metadata import version
    for name in ("openai", "openpyxl", "pydantic", "mcp", "jsonschema", "lxml"):
        print(name, version(name))
    PY

在目标数据库核验模块、Tools 和脱敏后的进程开关；以下 Odoo Shell 脚本不会读取/输出 Provider 密钥：

    venv/bin/python ./odoo-bin shell -c "$ODOO_CONFIG" -d "$ODOO_DB" <<'PY'
    from odoo import tools
    modules = env["ir.module.module"].search([
        ("name", "in", ["office_engine_odoo", "office_engine_m2"]),
    ])
    print("modules", [(m.name, m.state, m.latest_version) for m in modules])
    active_tools = env["llm.tool"].search([
        ("name", "in", ["office", "odoo_record_retriever"]),
        ("active", "=", True),
    ])
    print("active_tools", active_tools.mapped("name"))
    print("external_dispatch_enabled", bool(tools.config.get(
        "office_engine_m2_external_provider_dispatch_enabled", False
    )))
    print("provider_limits_configured", bool(
        tools.config.get("office_engine_m2_provider_max_output_tokens")
        and tools.config.get("office_engine_m2_provider_timeout_seconds")
        and tools.config.get("office_engine_m2_provider_memory_limit")
    ))
    PY

该检查不能替代真实 Provider API/UI 验收，也不证明当前业务用户有权访问特定记录。

## 8. 部署后 Smoke Test 和 UAT 准入

1. Odoo 启动成功，无 ImportError、Addon 外部依赖错误、Registry 或数据库错误。
2. office_engine_odoo、office_engine_m2 为 installed；office、odoo_record_retriever 两个 Tool 均 active。
3. dispatch=False 时 Office 应返回受控 blocked，且无 Provider 请求。
4. 授权启用并正确配置后，以合成数据调用无模板 XLSX create：得到附件、V1/Current/SHA，且下载文件可独立读取。
5. 同 Thread edit 生成 Candidate 时 Current 不变；Accept 推进 Current；另一个 Candidate Reject 后 Current 不变。
6. Finalize 附件 SHA 与 Accepted Current 一致。
7. 普通测试用户的 Retriever 查询遵循 Record Rules；未授权用户不获得记录内容。
8. 运行本节自动化回归，并把 Mock、Odoo TransactionCase、真实 Provider 和真实 UI 证据分层记录。

只有安装冒烟完成，不代表业务 UAT 已通过。UAT 准入还需要非生产环境、测试用户、可见工具、适用数据授权、可核对的附件/版本证据及负责人确定的数据范围。

## 9. 自动化回归命令

纯 Python XLSX/OOXML 测试：

    PYTHONPATH=mymodules venv/bin/python -m pytest -q mymodules/office_verify/tests mymodules/office_core/tests

Odoo TransactionCase/M1-M2 受影响回归（会升级模块并写入测试记录，只能对非生产库执行）：

    venv/bin/python ./odoo-bin -c "$ODOO_CONFIG" -d "$ODOO_DB" -u office_engine_odoo,office_engine_m2 --test-enable --test-tags /office_engine_odoo,/office_engine_m2 --stop-after-init --log-level=test

Responses Adapter SDK Mock 只验证请求/响应适配，不证明真实 Provider 执行或 XLSX 云端编辑成功。真实 Provider 及 UI HVR 应记录请求标识、文件 SHA、耗时、Usage（如可得）和容器清理状态；不要记录 API Key 或不必要的业务字段。

## 10. 故障排查

| 现象 | 检查点 |
|---|---|
| Apps 找不到模块 | 检查部署 Odoo 配置中的 addons_path 是否含 mymodules 与 mymodules/odoo-llm |
| manifest 依赖缺失 | 检查仓库模块目录、web_json_editor 和 Office 专用 Python 依赖；不要删除 manifest 依赖 |
| ImportError | 用与 Odoo 服务相同的 venv 执行 pip check；确认服务没有使用其他 Python |
| Provider dispatch disabled | 开关默认 false；检查实际进程读取的配置并在授权后修改；重启服务后再核验 |
| Dispatch 已开但被阻断 | 核对 Thread 模型的 Provider 为 OpenAI、token/timeout 为正数、memory 为允许档位、进程已加载新配置 |
| Agent 未调用 Tool | 检查 Tool active、Thread Tool 绑定、Thread 模型及服务端日志；不要用 Tool 参数绕过门禁 |
| Provider 连接/超时 | 核对 Odoo 主机的 HTTPS 出站、DNS、代理、账户额度；Adapter 禁用自动重试，未知执行结果不能盲目重发 |
| 没生成 XLSX/Candidate | 检查 Responses 完成状态、是否正好返回一个可下载文件及 Adapter/Validator 日志 |
| Candidate FAILED | 查看服务端 Validation Receipt 的技术原因；FAILED 不可由 Accept 绕过，PARTIALLY_VERIFIED 需披露未知范围 |
| 下载被拒绝 | 检查当前用户 Thread/附件权限及附件私有绑定，不要把附件改为公开 |
| 文件超限 | 当前版本附件上限 32 MiB；不要从 Prompt 或 Agent 参数绕过 |

## 11. 回滚

模块升级可能改变数据库结构；仅回滚 Python 代码不能回滚数据库。升级前备份数据库和同一时间点的 Odoo filestore。

1. 停止目标 Odoo 服务。
2. 回到上一个批准的代码发布物及其依赖版本。
3. 将数据库与匹配的 filestore 恢复到隔离恢复库/目录，验证附件可读。
4. 在隔离恢复实例验证模块 Registry、M1 和 Thread 附件，再由环境负责人决定服务切换。
5. 仅关闭 Provider 调度时，将受信任配置改为 False 并重启；不需要删除 Provider 凭证或附件。

建议由 DBA 在目标维护环境执行数据库备份。密码通过 pgpass 或组织凭据管理工具提供，不写进命令行：

    mkdir -p "$BACKUP_DIR"
    pg_dump -Fc -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$ODOO_DB" -f "$BACKUP_DIR/$ODOO_DB-before-office.dump"

filestore 通常位于 Odoo data_dir/filestore/<database>。data_dir、备份工具、服务管理命令需要部署管理员确认；不要仅恢复数据库而忽略附件 filestore。

## 12. 管理员需提供的环境参数

- 批准的代码提交/归档及校验值。
- Odoo 配置文件、服务管理器/服务名称、实际 venv/Python 路径。
- addons_path、data_dir。
- 非生产 PostgreSQL host/port/database/user；认证凭据不放在文档或日志。
- 测试用户、公司、Thread、附件权限与可访问的测试数据范围。
- OpenAI Provider/模型、账户对 Hosted Code Interpreter 的可用性及凭证注入方式。
- Provider dispatch 启用决定、外发批准范围和调用/费用预算。
- 数据库及 filestore 备份位置、恢复负责人。
