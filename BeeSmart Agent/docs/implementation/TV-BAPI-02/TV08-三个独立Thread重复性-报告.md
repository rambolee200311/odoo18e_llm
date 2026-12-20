# TV-BAPI-02 TV08 — 三个独立 Thread 的重复性

## 结论：INCOMPLETE（核心摘要重复；交付物一致性未充分证明）

三个独立 Thread 使用同一原始提示词及已发布 Skill v1，均调用三个 API，并报告一致的核心汇总：期初/期末库存、90 个日产品汇总、1,800 个产品/货位日记录、零条超 180 天明细、无对账差异。每个 Run 均成功，Skill 关联一致。

### 重复 A

Thread `23430` / Run `6652b6f504bc4ef29cb871a71468a68d`；API01 669/673 行、API02 15,661 行、API03 673 行。11 Responses、20 Function Calls；Input 197,917（Cached 177,733、Cache-write 20,151），Output 12,206，Reasoning 3,900；USD `0.010402505`；175.046 秒。Worker 两次失败后成功。生成两个同名 Excel 附件（55,726 与 53,736 字节），另有两个 List View Action；附件结构的超期/异常页行数存在差异。

### 重复 B

Thread `23431` / Run `4743f6bb4de5401dade2d5ef5c5c9905`；相同三 API 行数。12 Responses、27 Function Calls；Input 199,927（Cached 185,572、Cache-write 14,319），Output 9,133，Reasoning 3,753；USD `0.008215695`；155.892 秒。没有 Worker 失败，但 `export_xlsx` 有 7 次失败/重试。生成 5 个分表工作簿及一个汇总工作簿，所有附件均可解析；List View Action 1237 为 0 行。

### 重复 C

Thread `23432` / Run `2be4fb0e11a04885ba7afe9e4b0ab835`；相同三 API 行数。9 Responses、16 Function Calls；Input 133,642（Cached 120,237、Cache-write 13,378），Output 8,544，Reasoning 3,811；USD `0.007149320`；143.414 秒。产生两个同名工作簿（54,632 与 54,467 字节），均结构有效；创建 List View Action 1238。

### 汇总及缺口

三次共 32 Responses、63 Function Calls、成本 USD `0.025767520`，Run 耗时合计 474.352 秒（并行/顺序壁钟总时长不作解释）。三个 Run 报告的核心数据汇总一致，Dataset 行数一致；16 个相关 xlsx 附件均 ZIP 完整、可解析。A/C 重复生成同名但结构/大小不同的附件，B 输出多个分表且发生导出重试。未逐格比较工作簿业务值，也未通过浏览器实际打开三个 List View 页面核对呈现数据。因此不能将交付物及页面结果的一致性判为通过，保留 INCOMPLETE。
