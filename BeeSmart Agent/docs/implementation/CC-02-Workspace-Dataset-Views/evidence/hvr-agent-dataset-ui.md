# Browser Evidence — CC-02 Agent Dataset and Native Action Isolation

Date: 2026-12-16 (Asia/Shanghai)
Environment: local non-production Odoo, http://127.0.0.1:8070
Module: wd_agent 18.0.1.0.45

## B user — TV01 Action 1489

- Thread 41498, model gpt-6-luna, ordinary user tv-private-skill-b.
- Opened /odoo/action-1489 titled “[BeeSmart Agent Action] 1345 Hoymiles 2026年9月出库订单”.
- Browser displayed the result table. Database read-only audit confirmed the action resolves to wd.agent.result.row, Header 1242 owner 1345, 248 Header rows and 248 rows under the Action domain.
- Actual columns: 订单号、订单日期、Reference、出库日期. The requested related outbound picking number is absent.

## B user — TV02 Action 1490

- Thread 41499, model gpt-6-luna, ordinary user tv-private-skill-b.
- Opened /odoo/action-1490 titled “[BeeSmart Agent Action] 1345 SUNRISE 项目当前库存明细（权限可读字段）”.
- Browser Accessibility Tree showed pager 1–41 / 41 and columns 产品编码、产品名称、仓库、库位、现存数量、预留数量. There were no create/edit/delete controls.
- Read-only audit confirmed fixed result model wd.agent.result.row, Header 1244 owner 1345, 41 Header rows and 41 rows under the Action domain.

## A user — direct URL and Dataset denial

- After logging out B, ordinary user tv-private-skill-a opened /odoo/action-1490 directly.
- The browser title was Odoo; the Accessibility Tree contained no rows or business data. Screenshot observed during the browser session was an entirely blank Odoo page. There was no explicit denial message in the visible page, so friendly denial UX is not verified.
- Read-only Odoo Shell under A found zero rows through the Action domain. Direct Header and Row read both raised AgentInternalAccessError. The Action owner check raised AgentInternalAccessError and normal ir.actions.act_window.read raised AccessError. No Dataset content was returned.

## A user — original business menu

- Under the same A session, /odoo/action-686 displayed “Outbound Orders”, the standard native columns and pager 1–80 / 2785.
- This confirms the Agent Dataset Action did not replace the original business menu view.

Browser evidence is recorded here as captured AX and screenshot observations. No screenshot file was saved to the workspace. The native-menu Administrator observation is separately preserved in native-outbound-menu-ui.md.

## B user — user-revised TV03 category filter, isolated AWS clone

- User explicitly changed the prompt scope to products whose category name contains Sunrise after the prior project-association attempt failed; this was a new Thread, not an overwrite or retry of the old Run.
- Environment: isolated cloned database `cc02_hvr_20261216` on the approved AWS test host; local browser tunnel `127.0.0.1:28092`; ordinary user CC04 TV User B, UID 1343.
- Thread 23403, Message 288, Run `403bfc15ad014a739d1283bb701ec052`, model `gpt-6-luna`.
- Browser opened `/odoo/action-1217`, titled “[BeeSmart Agent Action] 1343 Sunrise 产品分类库存汇总”. Rendered list columns were 产品编码、产品名称、现存数量、预留数量、可用数量. No create/edit/delete controls were present.
- Read-only database audit: source Dataset Header 675 had 1,317 persisted rows; calculated Header 676 had 218 persisted rows. Action 1217 used model `wd.agent.result.row`, explicitly bound View 3733 and Search View 3734, and domain `result_set_id=676`. List View XML had `create=false`, `edit=false`, `delete=false`; both views had priority 9999 and owner 1343.
- The Agent made two `execute_local_script` calls within the same Run: the first failed with `script_execution_failed`; the second succeeded, followed by `create_dataset_view`. This single in-task correction is preserved in the independent TV03B report and runtime JSONL.
- Cost snapshot is partial / `rate_missing`; known USD subtotal 0 is not a cost claim. Hosted CI was not used.
- UI was observed live; no screenshot file was saved. Action and Dataset state are independently supported by read-only DB evidence.

## A user — requested TV01/TV02 reruns, local Docker (2026-12-16)

- Ordinary user `tv-private-skill-a`, UID 1344, was used for both independent new Threads; `base.group_system=False`. Knowledge Mode was Auto. No permission, source, Mapping, Worker or model setting was changed.
- TV01 Thread 41501 / Message 1729 / Run `3ed6c3528de7436cb82b33252734ab5b` created Action 1491. The UI showed 订单号、订单日期、Reference、出库日期; the requested 关联出库单号 was absent. The result page rendered the Dataset rows and no create/edit/delete controls.
- TV02 Thread 41502 / Message 1731 / Run `9b8b337935444f1da11b48cfc3d018f4` ended with “请求未完成（UserError）”; no Action or result rows were created.
- Captured screenshots: [TV01 Thread](cc02-tv01-rerun-20261216-thread.png), [TV01 Action 1491](cc02-tv01-rerun-20261216-action-1491.png), [TV02 failure](cc02-tv02-rerun-20261216-error.png). Full execution and call details are in [TV01 rerun report](../TV01-Rerun-20261216-Execution-Report.md) and [TV02 rerun report](../TV02-Rerun-20261216-Execution-Report.md).
