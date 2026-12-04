# RCA-008 — 重新查询与文件版本恢复

**关联缺陷：** DEF-M4-007  
**状态：** NOT REACHED（重新查询失败，版本写入未执行）

## TV-20 实际边界

| Thread | Retriever 行为 | Office / 版本行为 |
|---|---|---|
| 811 | 搜索标准 `stock.picking`，Domain 使用 project name、confirmed state、outgoing 和日期条件，结果 0 | 没有 Office `export_records` / edit 调用，没有新版本；TV-19 既有版本 449 仍为最后版本。 |
| 824 | Discovery 返回 0 个模型 | 没有 Office 调用，没有工作簿版本。 |
| 825 | 一次 search 返回 `INVALID_QUERY`，之后 discovery 成功但 `models=[]` | 没有 Office 调用，没有工作簿版本。 |

## 结论

所有序列均在取得可用完整源数据前停止。没有一轮进入“Collector → Office → Candidate → Accept → 新版本”的路径。因此 M4 TV-20 失败不能证明 M2/M3 版本管理、Current 指针或旧文件保留机制有缺陷；已知的是模型 / 查询选择失败造成版本生成不可达。版本恢复能力保持待验证，而非 PASS 或已确认根因。
