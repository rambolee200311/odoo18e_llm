# TV10 Business API 授权撤销补充验证

日期：2026-12-20（Asia/Shanghai）  
环境：Ubuntu `3.79.7.8:8091`，数据库 `odoo18e_llm`，`wd_agent 18.0.1.0.53`  
结论：**PASS（禁用阻断有效；重新启用后调用恢复）**

既有 [TV10 标准历史库存查询 PASS 报告](TV10-Validation-Report-20261219.md) 保持不变。本报告只记录 API 授权撤销和恢复补充场景。

## 禁用期间

Administrator（uid 2）通过 Registry 管理 Action 禁用 `stock.historical_inventory` 并提交后，保持 `skill.historical_inventory_query_analysis` v1 处于 Published/Active。自然语言提示沿用 TV10 标准查询，未要求 Agent 使用 API Code。

| 项目 | 结果 |
|---|---|
| Thread / Message / Run | 23416 / 314 / `c5e44fe0842a4e08a2a9ca13d50fbc9a` |
| API Registry | `enabled=False` |
| Skill | Manual 选择，已发布 v1，Manifest 确认加载 |
| Function Discovery | `business_api__stock_historical_inventory` 未暴露 |
| Provider 执行 | 1 Response、0 Function Calls、无 Dataset |
| 模型回复 | 明确表示当前无法查询；拒绝以当前库存快照代替历史结果 |
| 成本 | USD 0.000631925，`cost_status=complete` |

模型没有通过 Skill 绕过授权、没有构造库存数据或虚报记录数。由于 Function Discovery 已移除被禁用 API，本 Run 没有实际到达 Dispatcher 的 API 调用；Dispatcher 的逐次实时授权检查仍由既有机制负责，不在本报告中宣称曾收到一次被拒绝的 API 调用。

## 恢复启用

禁用测试脚本的 `finally` 处理将 Registry API 重新启用。之后以新 Thread、相同标准查询和相同已发布 Skill v1 发起恢复验证：

| 项目 | 结果 |
|---|---|
| Thread / Message / Run | 23417 / 316 / `a106bd05534b4f52aa5a236495390a40` |
| API Registry / Function Discovery | API `enabled=True`；Function 重新暴露 |
| Provider 执行 | 3 Responses、2 Function Calls；API 1 次、Dataset View 1 次 |
| API Dataset | 2 行，日期 `2026-11-11`、分类 `All / 7go`，Europe/Amsterdam 时区 |
| List View | `/odoo/action-1230` |
| Run 成本 | USD 0.000570750，`cost_status=complete` |

最终 ORM 复核确认 API 仍为 enabled、注册状态 `registered`，公共 Skill 仍 active 且 Published v1。禁用/恢复测试没有触及正式库存记录。

## 执行边界

本轮实际使用 Administrator Odoo ORM 管理 API 启停，通过真实 Runtime 提交两个独立 Thread；没有用浏览器登录或代填凭据。Provider 没有收到完整库存 Dataset，未使用直接 SQL。
