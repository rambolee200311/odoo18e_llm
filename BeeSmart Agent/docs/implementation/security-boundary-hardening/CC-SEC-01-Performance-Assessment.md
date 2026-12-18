# CC-SEC-01 — 性能评估

## 测量环境与方法

测量在本地 Docker Odoo 的既有 `odoo18e_llm` 数据库执行。没有新建数据库、调用真实模型或进行并发/100 用户压测。最新测量来自归档日志 `evidence/2026-12-17/ATR-RUN-r39-ccsec01-worker-expiry-history.log` 中的 `test_dataset_source_manifest_authorization_scaling`。

测试分别创建 10、250、2,000 条合成 `res.partner` 来源记录，并对实际来源授权清单执行 `_check_source_authorization(header, _fresh=True)`。记录清单紧凑 JSON 字节数、PostgreSQL `pg_column_size(authorization_manifest_json)`、授权复核期间 SQL 语句数、墙钟耗时、进程 CPU 与 Python `tracemalloc` 峰值增量。每个规模为单次隔离测试测量，不是统计性能基准。

## Dataset 来源授权开销

| 来源记录数 | 清单 JSON | PostgreSQL 存储 | 授权复核 SQL 数 | 墙钟时间 | CPU 时间 | Python 分配峰值增量 |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 187 B | 364 B | 6 | 4.743 ms | 3.653 ms | 9,487 B |
| 250 | 1,627 B | 1,094 B | 6 | 18.674 ms | 14.679 ms | 49,978 B |
| 2,000 | 12,127 B | 7,025 B | 12 | 110.358 ms | 96.195 ms | 154,566 B |

数字仅代表当前 fixture、数据库状态和本机 Docker 条件。测试只覆盖单一来源模型及指定字段/记录集合；不能外推至多来源、深层关系、大型业务行、并发、多 Worker 竞争或生产硬件。清单 SQL 数不是整次 Dataset 展示查询的 SQL 总数。

## Capability 新 Cursor 微基准

r39 对授权检查重复 20 次：

| 路径 | Median | P95 |
|---|---:|---:|
| 同一 Cursor | 0.408 ms | 0.568 ms |
| 新 Cursor | 0.809 ms | 0.976 ms |

这是轻量微基准，不含完整 HTTP/RPC、复杂 ORM 读取、Provider 等待或端到端 Worker 执行。历史 r18/r35 测量保留在旧 ATR 和原始日志中，最新值以 r39 为准。

## 尚未测量及结论

- 多来源、关系深度及超大来源清单的存储和授权成本分布。
- 多层 Derived Dataset、HTTP/Action/RPC/Export 每种访问入口的开销。
- 多 Worker 并发和数据库连接池资源使用。
- Hosted CI 文件上传/下载、容器复用及输出交付开销。
- 统计样本、重复运行方差及目标生产平台测量。

当前是**局部规模测量完成**，不是整体性能验收通过。没有设契约之外的性能阈值，也没有据此添加缓存、行数限制或其他运行门禁。性能结果不改变持续授权边界。
