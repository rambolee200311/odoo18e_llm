# HVR-04 可见列与 Office 路由 RCA / 复验

日期：2026-11-27  
范围：只调查 HVR-04 第二轮可见性问题及 action=edit 路由；保留早期失败记录。

## 结论

HVR-04 现已完成补测。HVR-05 另按负责人决定关闭，HVR-06 的结果见 HVR06 证据。

## 1. 产品明细描述列为何隐藏

- v1290 最终下载件的业务数据 Oracle 为 PASS，但工作表的“产品明细描述”列 hidden 属性为 true；它位于第 6 列。隐藏的内部身份列位于第 7 列，两者需分别处理。
- 源工作簿此前将第 6 列用于内部身份用途并设为隐藏。新增业务列占用该列后，Provider 返回的 XLSX 仍保留了该列隐藏状态。直接文件层原因已由 XLSX 列维度及下载件验证。
- Hosted Code Interpreter 的逐行执行语句没有被保存，远端执行环境已清理。因此不能断言模型是有意隐藏，或把原因归给具体 Python 语句；精确生成原因仍 UNKNOWN。
- v1324 的通用格式编辑只将业务列设为可见，保留内部身份列隐藏，未改任何单元格值、表头、行数或其他列可见性。

## 2. action=edit 为何进入 export_records

- Thread 3666 于 10:35 的真实 UI 记录显示 Provider 工具参数 action=edit、workbook_source=current，同时带空 source_query、空 collections 和空 tables。
- 同一调用实际返回 action=export_records、export_rejected、export_plan_or_integrity_invalid，提示缺少 tables plan。故障发生在 Office 工具分派/运行时行为边界；不是 Agent 把 action 写成 export_records，也未执行数据重查。
- 现有分派实现 office_action.py:44 以 action 是否等于 export_records 决定进入 M3 Collector；其他动作交由 M2。Schema 和 Agent 指引现明确：对既有工作簿的纯编辑选 edit，导出专用参数可空，不需重新取 Odoo 记录或 tables plan。
- 真实 UI 修正调用收到 action=edit 回执，基于 current workbook 创建 v1324，未调用 Collector。该调用随后通过 Accept、Finalize 和标准 Odoo Discuss 下载完成。
- 10:35 发生错误时正在运行的服务端代码/注册表快照未留档。当前源码分派及修复后 UI 结果符合 action 优先契约；但究竟是当时运行实例未加载该版本，还是运行期的其他分派状态，历史运行时根因不能唯一确认（UNKNOWN）。不把推测写成已证实事实。

## 3. 文件、Oracle 与生命周期证据

| 项目 | 结果 |
|---|---|
| v1290 输入 SHA-256 | 5b2b87d9c3e38a3af7b1ee29eb26eabe9152ebba2f5199dc0146225d467dd419 |
| v1324 Candidate 与实际 UI 下载 SHA-256 | f3c193fd8568b6a5b3f4accd27857803dd6e4de7c2c3613557a6945a32a09d9e |
| 订单及文件结构 | 248 个唯一订单身份、249 行含表头；原工作表和全部 7 个表头保持一致 |
| 数据保持 | 所有单元格值与 v1290 相同，0 差异；既有数据 Oracle 为 PASS |
| 可见性 | 产品明细描述列 visible；内部身份列仍 hidden；其他列显示状态不变 |
| 生命周期 | Thread 3666 中真实 UI Accept、Finalize、标准附件 Download 完成 |
| 自动化 | ATR-RUN-019：M3 组件回归 90 tests，0 failed、0 errors |

逐项检查结果见 HVR04_104_v1324_final_download_oracle_check.py 和 HVR04_106_v1324_final_download_oracle_20261127.json（该 JSON 文件 SHA-256：5bc1958578b199bf6d096bd702c3d8c359adb433147faadab3ce44a568333e58）。真实 UI 快照见 HVR04_107_final_ui_thread_snapshot_20261127.txt；候选、Finalize、下载截图分别见 HVR04_102、103 和本目录对应证据。M3 回归原始日志见 ATR-RUN-019_M3_route_fix_regression_20261127.log。

## 4. 判定边界

HVR-04 修正后的可见性补测 PASS，且原两轮业务数据与生命周期核验继续成立。此前 HVR-04 的范围错误、空值及格式失败历史全部保留。候选状态回执仍为 PARTIALLY_VERIFIED；这里的 PASS 仅覆盖独立 Oracle 明确列出的文件、数据保持及呈现检查。
