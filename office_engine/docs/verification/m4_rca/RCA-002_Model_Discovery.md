# RCA-002 — 通用业务模型发现

**关联缺陷：** DEF-M4-001  
**状态：** 根因部分确认（发现器词面边界与 Agent 未按提示重试均有证据）  
**基线：** `8f7ebd259cda414baae46fa91b1d55948ba481a0`

## Registry 与当前用户可见数据

通过 Registry / ORM 核对，目标模型为 `world.depot.outbound.order`，描述 `Outbound Order`，记录名字段 `billno`。`project` 是到 `project.project` 的 Many2one；`outbound_order_product_ids` 是到 `world.depot.outbound.order.product` 的 One2many，反向字段为 `outbound_order_id`。明细模型含 `product_id`、`quantity`、`default_code` 等字段。

以 Thread 826 的当前用户 `with_user(thread.user_id)` 且 `env.su=False` 查询现有开发数据：项目 ID 29 可读；该项目有 137 张出库订单、340 条明细，其中 132 张订单有明细、5 张没有明细。数据确实存在且对当前 UI 用户可读，因此“没有符合条件的出库订单”不是本次误报的原因。

## 实际调用

| Thread | Discovery query | 结果 | 后续行为 |
|---|---|---|---|
| 794 | `出库订单和产品明细对应的Odoo模型` | `models=[]` | 再试 `stock picking delivery orders products move lines project`，仍为空；没有 `describe`，随后误用 `office(action=create)`。 |
| 826 | `Find Odoo models for outgoing delivery orders and their product line details for project ...` | `models=[]` | 没有缩短关键词或 `describe`；转向标准 `stock.picking`，两次查询均为 0。 |
| 797 | 长句描述 sales order 字段 | `models=[]` | 改查 `sale.order` 后得到 9 个模型，再 describe 标准销售订单；之后仍未找到目标出库模型。 |

## 代码与提示证据

- M3 `_retriever_discover()` 只将用户 query 与 Registry 模型技术名、`_description` 做 `casefold()` 后的子串匹配，没有翻译、同义词或语义检索：`office_engine/office_engine_m3/models/llm_tool.py:291-310`。
- 实际 Registry 描述是英文 `Outbound Order`；中文 `出库订单` 与 `outgoing delivery orders` 都不包含该描述的连续子串，返回空集合符合当前实现。
- M3 system guidance 明确要求使用短且有区分度的业务名词，空结果后换更短 / 单数核心短语重试，再 `describe`：`office_engine/office_engine_m3/models/llm_thread.py:181-190`。Thread 794 第二次仍发长而宽泛的英文词组；Thread 826 未重试，也未 describe。

## 根因结论

首个失败点是自然语言业务词到 Registry 查询词的映射。当前 Retriever 的确定性契约是词面子串发现，而不是语义模型发现；Agent 没有遵循已注入的短语重试流程，随后猜测标准 Odoo 模型。工具本身按当前契约返回了正确的空结果，但该契约不足以覆盖中英业务名称差异。

**影响：** TV-01、TV-05、TV-13、TV-15 及 TV-17～20 多轮的模型选择在后续检索 / 文件阶段之前已失败或走错模型。  
**不确定项：** 未保存历史 Provider 原始 prompt / 完整工具 schema，不能判断模型未重试完全由上下文遗漏、注意力选择还是模型随机性导致。

## 候选后续验证

比较短词重试、模型描述 / 可配置别名、跨语言名称映射及语义候选发现的通用可行性；不在本 RCA 中选架构或修改代码。
