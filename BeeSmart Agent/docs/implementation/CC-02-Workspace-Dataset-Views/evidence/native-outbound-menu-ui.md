# Browser Evidence — Original Outbound Menu and Agent Dataset Isolation

- Date: 2026-12-16 (Asia/Shanghai)
- Environment: local non-production Odoo, http://127.0.0.1:8070
- Module: wd_agent 18.0.1.0.45

## Ordinary user A — original business menu

A, an ordinary internal user, opened WorldDepot > Outbound > Orders at /odoo/action-686. The page title was Outbound Orders, pager 1–80 / 2785. Standard columns included BillNo, Order Type, Reference, Order Date, Planning Date, Owner, Project, Unload Company/Recipient, Loading/Pickup/Courier Reference and State. The native Action/View remained in use.

## Ordinary user B — Agent Dataset lists

- TV01 Action 1489 at /odoo/action-1489 opened a read-only table. The persisted Dataset Header and rows both contained 248 rows; displayed columns were order number, order date, Reference and order field o_date. The requested related picking number was absent.
- TV02 Action 1490 at /odoo/action-1490 opened a read-only table. The pager showed 1–41 / 41 and columns product code/name, warehouse, location, on-hand and reserved quantity. No create/edit/delete controls were observed.

## Ordinary user A — direct access to B Dataset Action

After logging out B and logging in as A, direct navigation to /odoo/action-1490 resulted in an Odoo page with no rows or business content. The screenshot observed in the browser session was blank white. The AX tree contained only the Odoo web area and no error message.

Read-only Odoo Shell checks under A independently confirmed:
- Dataset search via the action domain returned 0 rows.
- Direct reads of B-owned Dataset Header and Row raised AgentInternalAccessError with result_owner_mismatch.
- Agent Action owner check raised AgentInternalAccessError.
- Native ir.actions.act_window.read raised AccessError.

No Dataset content was returned to A. A user-friendly explicit rejection message was not observed. The screenshot was captured in the live browser session but was not saved as a workspace image file.

The original Administrator-only menu observation is retained here as historical supplementary evidence; the new ordinary-user observations supersede its limitation for menu isolation.