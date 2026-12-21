## Purpose

This public Mapping contains navigation metadata for existing Odoo Window Actions. It is independent of Business Skills and can describe any business model for which the current user passes the existing model read authorization and the Action passes the server-side validation rules.

Each entry names a model, a business scenario, and the XML ID of an existing Action. Add or update entries here and publish this Mapping to make navigation metadata available; no code or Skill association is required. Action metadata is only for constructing ordinary record URLs. It does not execute Actions or grant access to business records.

```wd_agent_actions
[
  {"model": "world.depot.inbound.order", "scenario": "non-SUNRISE inbound orders", "action_xmlid": "worlddepot.action_inbound_order"},
  {"model": "world.depot.inbound.order", "scenario": "SUNRISE inbound orders", "action_xmlid": "stock_barcode_lite.action_stock_barcode_lite_sunrise_inbound_order"},
  {"model": "world.depot.outbound.order", "scenario": "non-SUNRISE outbound orders", "action_xmlid": "worlddepot.action_outbound_order"},
  {"model": "world.depot.outbound.order", "scenario": "SUNRISE outbound orders", "action_xmlid": "stock_barcode_lite.action_stock_barcode_lite_sunrise_outbound_order"},
  {"model": "stock.picking", "scenario": "stock picking records", "action_xmlid": "stock.action_picking_tree_all"}
]
```
