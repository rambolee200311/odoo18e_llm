# Office Engine 历史复盘：物理文档清单与阅读覆盖说明

**状态：** 复盘底稿；尚未形成新的中期报告或最终审计结论  
**清点根目录：** `office_engine/docs/`  
**复盘范围：** Office Engine M1–M4 及其直接设计/验收记录。Global Search 文档、仓库源码、`.git` 对象和 Codex 对话导出不计作 Office Engine 物理文档；Git 记录另行核对。  
**清点方法：** 对根目录递归枚举每个物理文件，记录相对路径、范围、阶段推定、扩展名、文件类别、字节数和 SHA-256；CSV 每一行对应一个物理文件。SHA 只代表本次工作树快照，不是 Git 提交或不可变档案证明。

## 1. 交付清单

| 文件 | 用途 |
|---|---|
| [Office_Engine_Physical_Document_Inventory.csv](Office_Engine_Physical_Document_Inventory.csv) | 全量物理文件目录和 SHA-256；包括范围内外文件。清单自身有一行，但因自引用不计算自身哈希。 |
| [Office_Engine_Document_Event_Index.csv](Office_Engine_Document_Event_Index.csv) | 对 Markdown 文档提取标题、日期、状态词和章节标题的结构索引。它是定位辅助，不代表每条记录已人工判读。 |
| [Office_Engine_Component_Usage_Trace.md](Office_Engine_Component_Usage_Trace.md) | 跨阶段组件实际使用、兼容保留、退出主流程及 UNKNOWN。 |
| [M1 历史复盘初稿](Office_Engine_M1_Historical_Review.md) / [M2](Office_Engine_M2_Historical_Review.md) / [M3](Office_Engine_M3_Historical_Review.md) / [M4](Office_Engine_M4_Historical_Review.md) | 四份阶段历史重演底稿。 |

## 2. 物理快照和阅读覆盖

| 指标 | 当前值 | 定义 |
|---|---:|---|
| 物理文件总数 | 1,666 | 包括范围内外；Inventory 自身一行。新增中期报告 v2.0 后更新。 |
| Office Engine 范围内 | 1,563 | Global Search 范围另列。 |
| Global Search 范围外 | 103 | `global_search` 专用路径/上下文目录/前缀。 |
| 全部文件字节 | 150,434,531 | 当前快照非压缩文件大小总和；Inventory 自身大小/哈希留空。 |
| Office Engine 文件字节 | 149,541,539 | 当前快照非压缩文件大小总和。 |
| Office Engine Markdown | 447 | 包含不同历史版本和所有报告类型。 |
| Markdown 结构索引行 | 550 | 索引覆盖全部 Markdown，包含 103 份范围外 Global Search 文档；只做标题、日期、状态词、章节抽取。 |
| 用于事件重演的原始记录 | 265 | 四份阶段复盘引用且核对了相关内容；仅其中 54 份标为完整通读，其余为事件相关内容阅读。 |
| 完整通读 | 54 | `content_read_depth=FULL_DOCUMENT_READ`；Inventory 记录完整相对路径及阶段复盘引用。 |
| 已读相关内容、未证明全文通读 | 211 | `content_read_depth=EVENT_RELEVANT_CONTENT_REVIEWED_NOT_FULL_READ_PROOF`；引用仅证明被使用部分已核对。 |
| 文本/源记录待逐项核读 | 1,076 | 已物理清点/结构索引，但尚未逐项语义核读。 |
| 二进制仅元数据/哈希 | 108 | 图片、XLSX、PDF、压缩包等内容未逐份审阅。 |
| Python 字节码仅元数据 | 92 | 未反编译。 |
| `.DS_Store` 等 OS 元数据 | 14 | 不当作工程事件记录。 |

### 按阶段和复盘状态分布

阶段由相对路径中最先出现的 M1–M4 项目标记推定；跨阶段与范围外另列。物理文件数不表示事件数量。

| 阶段/范围 | 物理文件 | 事件相关内容已读（含全文） | 其中全文通读 | 待核读文本/源记录 | 二进制仅元数据 | pyc 仅元数据 |
|---|---:|---:|---:|---:|---:|---:|
| M1 | 172 | 58 | 0 | 94 | 10 | 10 |
| M2 | 485 | 116 | 41 | 311 | 33 | 25 |
| M3 | 134 | 33 | 3 | 88 | 7 | 6 |
| M4 | 608 | 47 | 10 | 470 | 51 | 40 |
| cross-phase | 267 | 11 | 0 | 113 | 7 | 11 |

## 3. 阅读覆盖定义与边界

Inventory 的 `review_status` 采用：

- `CITED_AND_REVIEWED_FOR_EVENT_REPLAY`：被阶段报告引用并核对，用于历史事件还原。
- `content_read_depth` 将阅读深度再分为 `FULL_DOCUMENT_READ`、`EVENT_RELEVANT_CONTENT_REVIEWED_NOT_FULL_READ_PROOF`、`STRUCTURE_ONLY_CONTENT_PENDING`、二进制/字节码元数据等。前一列表示事件使用状态，后一列表示实际内容阅读深度；不能将“用于事件重演”误读成通读全文。
- `REVIEW_DRAFT`、`COMPONENT_TRACE_DRAFT`、`COVERAGE_METHOD_NOTE`、`AUTO_EVENT_INDEX`：复盘派生材料。
- `STRUCTURE_INDEXED_CONTENT_REVIEW_PENDING`：只完成物理清点/结构索引，尚未逐项语义核读。
- `BINARY_METADATA_ONLY_CONTENT_NOT_READ`：二进制只清点大小和哈希。
- `BYTECODE_METADATA_ONLY_NOT_DISASSEMBLED`：`.pyc` 未反编译。
- `OS_METADATA_NOT_PROJECT_RECORD`、`OUT_OF_SCOPE_NOT_REVIEWED`、`SELF_REFERENCE_HASH_OMITTED`：OS 文件、范围外文件、Inventory 自身记录。

四份复盘优先核读 SRS/TDD/Plan/ADR、阶段 CC 及版本、IHR/ATR/HVR/FR、TV/RCA、实施复测和最终交付记录。仅当来源内容实际被阅读、在报告内用于事件判断时才标记为事件相关已读；只有逐段读完整个文件才标 `FULL_DOCUMENT_READ`。同文件夹中的其他报告、脚本或附件不会随之自动变成已读。

前一轮已逐份通读 CB-M2-CB-06 v0.1/v0.2、CB-07 v0.2、CB-08 v0.1、CB-09 v0.1/v0.2 及各自 IHR/ATR/HVR/FR，并读了 Route B 简化 HVR、8091 人工 UAT 和 CB-09 产品 HVR 补充记录，共 25 份。此前另读 CB-M2-CB-05 四个 CC 版本、CB-02 接受 Amendment、CB-03 Validator v0.1 及若干冻结 TDD Amendment。本轮继续逐份通读 CC-M4-01 v0.2 / IHR、CC-M4-02 v0.2 / IHR、CC-M4-05 HVR-04/05 追加范围、版本 1113 RCA 与 A/B TV 报告，共新增 7 份。M1 的 TDD v0.1/v0.2/冻结版在本轮只核读了路线相关章节，不计全文通读。相应路径与深度在 Inventory 中标注。新增的《Office_Engine_Midterm_Report_v2.md》是阶段综合派生稿，不计作新增原始事件阅读量。当前仍有 1,076 份文本/源记录待逐项核读，以及 108 份二进制仅记录元数据。故**本次不声称已经阅读所有物理记录，也不把四份阶段稿称为最终历史重演**。待核读项仍保留在 CSV；结构索引不能包装成“全读完”。历史版本按独立物理文件统计，SHA 区分当前工作树版本，不能据此推断文件创建时间或 Git 历史。

## 4. 证据限制

1. 当前可见 Git 历史从 2026-11-12 的 `a83b5b7` 起；M1/M2 较早提交和代码变更无法由当前 Git 对象独立重建。
2. 清单反映当前工作树，不证明文件何时创建、作者、是否曾用于运行或当时是否有效。
3. 本会话提供的负责人事实/裁定与同期工程记录分栏；缺少同期证据的时间、动机标 UNKNOWN。
4. 本轮只进行文件阅读、历史重演及派生清单维护；没有运行测试、Provider、Odoo 查询或 UI HVR，没有修改产品代码及历史工程文档。

四份阶段报告仍是初稿；中期报告和专项审计继续等待负责人审阅。
