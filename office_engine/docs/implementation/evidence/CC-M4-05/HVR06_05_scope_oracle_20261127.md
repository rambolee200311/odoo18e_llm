# HVR-06 隐藏 Oracle 范围计数（2026-11-27）

用途：在不向 Agent 提供模型、字段或计数答案的前提下，独立核对当前 UI 试跑所声称的订单范围。仅使用现有开发库 odoo18e_llm 的 ORM 查询，无写入。

## 复现方法

通过 Odoo shell 以当前开发库环境执行：

    for model_name, wanted_type, relation_field in [
        ('world.depot.inbound.order', 'inbound', 'inbound_order_product_ids'),
        ('world.depot.outbound.order', 'outbound', 'outbound_order_product_ids'),
    ]:
        M = env[model_name]
        base = [('project', '=', 1), ('date', '>=', '2026-06-01'),
                ('date', '<', '2026-10-01'), ('state', '=', 'confirm')]
        all_rows = M.search(base, order='date asc, id asc')
        counts = {value: sum(1 for row in all_rows if row.type == value)
                  for value, label in M._fields['type'].selection}
        rows = all_rows.filtered(lambda row: row.type == wanted_type)
        lines = rows.mapped(relation_field)
        print(model_name, len(all_rows), counts, wanted_type, len(rows),
              M._fields[relation_field].comodel_name, len(lines))

项目 ID 1 对应负责人已确认的主项目 HOYMILES。日期按订单业务日期；订单状态为 confirm。服务单按类型值排除。名称含 HOYMILES 的其他项目不纳入。

## 实际结果

| 模型类别 | 项目/日期/确认状态基础数量 | 类型分布 | 纳入类型 | 订单数 | 关联产品明细行数 |
|---|---:|---|---|---:|---:|
| 入库 | 228 | inbound 225；service 3；transfer 0 | inbound | 225 | 354 |
| 出库 | 619 | outbound 619；service 0；transfer 0 | outbound | 619 | 1,174 |

## 对照与边界

- Thread 3784 首个 Candidate v1325 仅含出库订单、出库产品明细和非月度产品汇总；未覆盖入库明细、按月汇总、月度订单数，且公式验证为 INSUFFICIENT_EVIDENCE。Candidate 文件 SHA-256：3cc46efff1e7cdae1f8caf9f52258cf2abcdc62cc31b6e0240eb34d335ccfaa3。它已由 Administrator 在真实 UI 拒绝。
- Agent 后续称入库 443、出库 1,546；与上述同一业务范围的 ORM Oracle 不一致。Agent 后续没有生成可核验工作簿。
- 订单查询完成后，Retriever 产品明细调用返回 INVALID_QUERY。Thread 的 mail.message 只保留工具开始消息及最终 assistant 说明，没有保存该调用的原始 Provider tool arguments。Assistant 说明指出字段参数名被生成成无效的 fields [，而非 fields 数组；该具体参数内容属于助手报告，未能从持久化原始参数独立核实。
- 因明细查询没有成功，当前没有完整数据 handoff、月度产品 Oracle、文件候选、Accept、Finalize 或下载；不能判 HVR-06 通过。

## 证据

- HVR06_02_candidate_v1325_ui_20261127.png
- HVR06_03_candidate_v1325.xlsx
- HVR06_04_retrieval_invalid_query_20261127.txt（真实 UI 对话快照，SHA-256 752ee27cbd302b40ff55142decc7e0ff5f0ffca0fe88844d6f87111ed0a1fdd7）
- HVR06_04_retrieval_invalid_query_20261127.jpg（真实 UI 截图，SHA-256 e7946d82c6aa8c4572501c29b66bd1bb80201fec0c26394fbbb924765e536a60）

