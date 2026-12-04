# HVR-04 名称匹配策略回归补遗（2026-11-24）

## 目的与边界

本补遗记录 HVR-04 暴露的自然语言业务名称匹配策略修正，以及继续验收前的真实 UI 状态。它不覆盖此前 HVR-04 失败记录，也不改变 Retriever Domain 执行语义。

## 查询规划策略

在 `office_engine/office_engine_m3/models/llm_thread.py:282-298` 的现有 Agent 指引中补充通用规则：

- 项目、客户、产品等普通人类可读名称默认使用 Odoo `ilike`，即对已描述的关联模型 `rec_name` 做大小写不敏感的包含匹配。
- 用户明确要求名称精确匹配时使用 `=ilike`，即大小写不敏感的精确匹配。
- 自然语言名称不使用大小写敏感的 `=`。
- 单据编号、唯一标识、编码、状态、日期及其他有类型含义的值，依其业务语义和 Registry 元数据选择操作符，不套用名称匹配规则。
- 多个匹配实体会改变结果集时向用户澄清；匹配方式不授权自动加入未说明的父子层级。

没有按 Hoymiles、特定模型或字段添加分支；没有修改 Retriever 的 Domain Schema 或 ORM 查询实现。公开工具契约保持不变。

## 自动化验证

通用 Agent system-prompt 回归断言位于 `office_engine/office_engine_m3/tests/test_silent_retrieval.py:591-597`，检查默认 `ilike`、明确精确请求的 `=ilike`、禁止对自然语言名称使用大小写敏感 `=`，以及编号、编码、状态等类型化值的独立边界；测试未引用任何业务专用模型或字段。

在 `odoo18e_llm` 上执行 `office_engine_m3` 模块升级及测试：

- 命令：`venv/bin/python odoo-bin -c odoo.conf -d odoo18e_llm --http-port=0 --stop-after-init -u office_engine_m3 --test-enable --test-tags /office_engine_m3`
- 结果：80 tests，0 failed，0 error。
- 完整日志：`../ATR-RUN-021_HVR04_name_matching_regression_20261124.log`。
- 另外，变更文件通过 `py_compile` 和 `git diff --check`。

## HVR-04 继续状态

真实测试 Thread 2807 已在 UI 收到日期澄清。用户回答按 Outbound Date 筛选，并授权包括名称含有 Hoymiles 的相关项目；用户还提供了一个项目页和一张现有出库单作为人工业务语境。系统重启后，浏览器现转到 Odoo 登录页，重定向目标仍为 `action-960?active_id=llm.thread_2807`。本次没有在 Agent 会话中发送新的业务澄清、没有执行该范围的业务查询，也没有生成或修改 Candidate。

登录页的实际浏览器截图：`20261124_rerun/10_login_takeover_required.png`。已调用 Browser 插件的 `requestUserTakeover("authentication")`；检查 30 秒后页面仍要求登录。需要用户在现有内置浏览器完成 Administrator 登录，之后才能从 Thread 2807 继续 HVR-04。该阻塞是当前浏览器认证状态，不能判作 Agent 功能失败或 HVR 通过。

在恢复 HVR 前，不能用本地 Oracle 查询、自动化测试、项目/订单链接导航或后端调用代替真实 Agent UI 流程。HVR-04 的 Candidate、Accept、Finalize、第二轮编辑、最终文件及下载均仍待真实 UI 证据。
