# CC-M3-08 Final Report — M3 本地验证机制最小消减

**日期：** 2026-12-01  
**冻结基线：** CC-M3-08 v0.1  
**状态：** 实施及 CC-M3-08-001～007 PASS；HVR-06 BLOCKED / NOT PASS；提交负责人关闭评审。  
**数据库：** 仅本地开发数据库 `odoo18e_llm`。

## 1. 结果摘要

按冻结契约完成最小范围代码变更和必要定向回归。M3 数据收集不再依赖工作表布局/Profile/隐藏身份列；本地业务结果诊断不再作为 Candidate 技术硬门禁。当前用户 ORM 权限、完整 Collector/Handoff 技术完整性、XLSX 有效性、SHA/版本、M2 Candidate/Accept/Reject/Current/Finalize 生命周期继续保留。

CC-M3-08-001～007 均 PASS。最终 `TestM3Export` 与 `TestSilentRetrieval` 的 Odoo 测试报告为 **70 tests、0 failures、0 errors**。最终和中间日志位于 [CC-M3-08 证据目录](evidence/CC-M3-08/)。没有执行 Git 提交或推送；没有清理工作区的其他修改。

## 2. 原 HVR-06 真实验收

在 001～007 通过后立即按原业务任务，通过 Administrator 的真实 Odoo UI、真实 Provider 和现有 Retriever/Office 工具执行了 HVR-06。Agent 在用户业务澄清后通过 `export_records` 生成 Candidate 1524，回执为 844 根记录、1,528 关系记录、handoff 540,524 bytes；真实 Provider/Hosted CI 调用已返回文件。

**但 HVR-06 未通过：**

- Candidate 回执为 `PARTIALLY_VERIFIED` / `INSUFFICIENT_EVIDENCE`，未独立验证业务结果。
- 回执报告 4 张工作表，而用户要求 3 张；实际文件不可读，因此第四张表是否隐藏或是否改变结果为 UNKNOWN。
- 内置浏览器阻止下载授权；尝试的 Odoo 文件 URL 显示 404。未通过命令行、ORM 附件读取或其他旁路获取文件。
- 未完成 Oracle 逐表/逐行核对，未 Accept、Finalize、下载，也没有最终文件 SHA/可读性证据。

因此当前只能确认 Agent 完成 Collector/Handoff/Hosted CI 并创建了可审阅 Candidate；不能确认最终业务结果正确或用户已收到文件。HVR-06 的完整证据、实际 Provider/工具回执和原因分类见 [HVR-06 执行记录](evidence/CC-M3-08/HVR-06/HVR-06_Execution_Record.md)。

## 3. 根因与责任边界

HVR 记录了一个确切的 Retriever `INVALID_QUERY`，但 Agent 后续继续并生成 Candidate；目前没有足够的原始调用参数去确认错误 Domain 的根因，也不能将它说成最终交付失败的唯一原因。输出回执的 `worksheet_count=4` 是与原任务要求不同的直接观察，工作簿内容未能读取，故不臆测第四表的作用。

下载失败的直接证据是浏览器安全 Gate 未批准下载，后续浏览器页面请求显示 404 并进入登录错误页；具体 URL/附件/会话根因 UNKNOWN。当前证据没有证明 CC-M3-08 代码导致浏览器限制，也没有证明工作簿本身无法下载。未修改产品下载机制，也未扩展本 CC 实施范围。

## 4. 交付文件

- [冻结 CC-M3-08 v0.1](CC-M3-08_M3本地验证机制最小消减_v0.1.md)
- [IHR-CC-M3-08](IHR-CC-M3-08.md)
- [ATR-CC-M3-08](ATR-CC-M3-08.md)
- [HVR-06 执行记录](evidence/CC-M3-08/HVR-06/HVR-06_Execution_Record.md)
- 自动化最终日志：`evidence/CC-M3-08/ATR-RUN-004_final.log`；前三轮及 HVR UI 截图、脱敏回执快照和 Provider HTTP/error 节录同目录保存。

临时 Administrator 凭据已恢复为原认证哈希；没有将临时密码写入报告或代码。未创建数据库、未访问生产环境。

## 5. 负责人关闭评审申请

**提交负责人决定。** 按冻结验收标准，HVR-06 只有在独立 Oracle、用户确认、Finalize、真实下载及文件核验完成后才可 PASS；本轮尚未满足这些条件。请负责人依据 CC-M3-08-001～007 的通过结果及 HVR-06 的 BLOCKED 证据决定 CC 是否保持开放或另行安排后续操作。实施方不自行宣布 CC-M3-08 CLOSED，也不把 Candidate 创建当作 HVR 完成。
