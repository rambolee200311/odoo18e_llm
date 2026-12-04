# SPK-M4-DISCOVERY-01：通用 Registry Discovery 方案比较

| 项目 | 内容 |
|---|---|
| 状态 | Spike 完成；推荐方向待评审，未形成产品实现 |
| 环境 | 开发库 odoo18e_llm；OpenAI GPT-5.6 Luna；模型 gpt-5.6-luna |
| 样本 | 10 个 Registry 模型候选、12 条合成中英文表达 |
| 证据 | 本目录 evidence/spikes/discovery_semantic_ranker_20261118.json、discovery_candidate_comparison_20261118.json |

## 1. 问题与现状

RCA-002 / B01/B03/A02 暴露了跨语言表达、长短句、同义表达和歧义下的候选发现不稳定。

实际代码 [llm_tool.py::_retriever_discover()](../../../office_engine_m3/models/llm_tool.py#L291-L310) 对 _name 和 _description 做不区分大小写的字面子串匹配，再按模型技术名排序；空 query 会返回当前 Registry 的分页候选。Schema 与 dispatch 位置见 [llm_tool.py](../../../office_engine_m3/models/llm_tool.py#L135-L194) 和 [执行分发](../../../office_engine_m3/models/llm_tool.py#L215-L289)。它不做跨语言语义扩展、别名映射或候选置信判断。历史 Agent E2E 的失败仍保留，Spike 不覆盖它们。

候选方向：

- A：增强通用 Registry 候选召回与语义排序。
- B：维护可配置 Business Object Mapping / Alias，将常见业务名称映射到模型候选。
- 不新增公开工具，继续沿用唯一 odoo_record_retriever 的 discover / describe / search。

## 2. 验证方法

从开发库只读获取 Registry 候选的技术名和英文描述；候选包括 product.template、product.product、sale.order、sale.order.line、stock.picking、stock.move、world.depot.outbound.order、res.partner、account.move、project.project。业务请求为 12 条合成自然语言表达，覆盖中文/英文、短语/长句、单复数和容易混淆的业务对象。

A 的最小原型是一次真实 OpenAI GPT-5.6 Luna 排序请求。Provider 只收到合成请求文本和预先选定的 10 个候选模型名/描述，不接收业务记录、字段、Domain、正确答案或 Oracle 标签。此实验只评估固定候选集上的排序与澄清，没有测量从完整 Odoo Registry 召回目标候选的能力。响应要求给出候选顺序及是否需要澄清。响应 ID 为 chatcmpl-ElUuWjHbtQoCkyEYwdVw5aFtIrFuN，批次耗时 15,359 ms。

B 使用独立测试脚本执行人工编制的可配置别名表，对同样 12 条文本做词边界/中文子串匹配；脚本配置只存在 Spike 证据中，未进入模块源码。Oracle 在 Provider 调用后根据任务语义标注目标候选集合及歧义类别。该配置是方案试验，不代表用户提供了词典，也不代表真实 Agent 结果。

现有字面 discover 基线以相同 10 个候选模型名称与英文描述执行精确子串判断。

## 3. 实际结果

| 指标 | 字面 discover 基线 | B：别名配置原型 | A：真实 Provider 排序原型 |
|---|---:|---:|---:|
| 固定 10 候选子集中的表达命中/排序结果 | 字面命中 2/12（Q05、Q10）；非全 Registry 统计 | 别名命中 10/12 | 目标候选排序 Top-3 命中 12/12；不是全 Registry 召回率 |
| 6 条明确意图的单一正确候选 | 1/6 命中（Q10；Q05 命中属于歧义表达） | 5/6 命中；Q04 无别名匹配 | Top-1 6/6 |
| 6 条存在业务歧义的表达 | 无歧义判断能力 | 2/6 返回多个候选；其中有错误候选或漏掉重要候选；3/6 只返回单候选、1/6 无候选 | 5/6 正确要求澄清；Q05 错将 Transfer 候选排第一且未澄清 |
| 误候选表现 | 仅字面命中的 Q05/Q10 | Q05、Q06、Q11 引入不相关 product.template 候选 | Top-3 含目标候选；Q05 的自信/澄清判断错误 |
| 维护性 | 无显式词典，但召回差 | 每种语言和业务同义表达需维护映射；冲突随词条增长 | 需测真实大 Registry 的候选规模、分页、上下文长度和排序性能 |

A 的歧义分类总计 11/12；在 6 条歧义表达中为 5/6。B 的 10/12 召回不代表 10 条结果都可靠：通用词会造成误候选，缺别名会漏掉 Q04/Q12；多候选本身也不是正确业务歧义判断的充分证据。逐项结果和 Oracle 标签见 comparison JSON。

## 4. 推荐及理由

建议把 A 作为通用发现主方向：优先用宽召回取得合理候选，再由现有 Agent 根据候选元数据进行语义排序；多个可能改变业务结果的候选应允许 Agent 继续 describe 或向用户澄清。B 可作为可配置的企业/公司术语补充召回来源，但不能成为唯一检索路径或对冲突词汇强行选定模型。

理由：固定 10 候选子集上的字面匹配仅命中 2/12；本次小样本 A 的目标排序 Top-3 命中为 12/12，明确意图 Top-1 为 6/6，且能够在 5/6 歧义场景提出澄清。此结果不能推导完整 Registry 的召回率。B 显示维护词典不能覆盖未预先登记的表达，且会产生误候选。建议是基于 Spike 的方向性推荐，不是已经验证可直接实施的架构；当前一次批量排序请求不是 Agent UI E2E，也没有评价工具调用稳定性。

## 5. 风险与未解决事项

- 候选集合只有 10 个模型，不代表完整生产 Registry；未测数千模型下召回、分页、上下文长度和排序性能。
- 只有 1 次 Provider 批次；没有跨 Thread 重复稳定性、单请求尾延迟、费用或提示注入评估。
- Q05 的歧义误判直接表明模型可能对业务对象过度自信，需要候选间隔、业务影响与澄清策略的盲测。
- 别名原型需人工维护，语言覆盖与模型权限/启用状态策略未评估；不得把别名配置用作业务权限控制。
- 尚未比较搜索索引、词元/向量召回或 Agent 自主空发现后重试的运行成本。
- 本轮没有向接受测试的 Agent 注入正确模型或字段答案；Provider ranker 自身收到 Registry 候选，是 A 方案原型的输入，不是用户侧 Agent 的预置答案。

## 6. TDD 接口建议

继续使用现有 discover 输入 query、limit、offset，结果沿用 models、description、rec_name 及现有分页信息；不新增公开工具。建议返回排序后的候选并保持同分按模型技术名稳定排序。不得把分数阈值、confidence 字段或自动确定唯一模型写成已验证 API。

没有匹配候选是成功的空结果，不是查询失败；Agent 可有界调整表达，再 describe 已发现候选；仍不能判断时澄清。非法参数用现有 INVALID_QUERY；模型不存在使用 MODEL_NOT_FOUND；权限错误使用 ACCESS_DENIED。语义排序候选池大小、阈值、别名合并/冲突和重复请求上限仍 OPEN，需在实现验收中用完整 Registry、真实 Provider 和盲测集确定。

