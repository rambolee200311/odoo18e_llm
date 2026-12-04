"""只读导出 CC-M4-07 Mapping 关系边的 Odoo Registry 证据。"""

import json


EDGE_FIELDS = {
    "world.depot.inbound.order": [
        "project", "project_category_id", "pick_type", "owner", "warehouse",
        "inbound_order_product_ids", "stock_picking_id",
    ],
    "world.depot.inbound.order.product": [
        "inbound_order_id", "project", "project_category_id", "product_id",
        "product_serial_number_ids", "inbound_order_product_pallet_ids",
    ],
    "world.depot.inbound.order.products.pallet": [
        "inbound_order_product_id", "project", "project_category_id", "product_id", "inbound_order_id",
    ],
    "world.depot.inbound.order.product.serial.number": ["inbound_order_product_id"],
    "world.depot.outbound.order": [
        "project", "owner", "warehouse", "pick_type", "unload_company", "delivery_company",
        "delivery_partner_id", "delivery_country_id", "outbound_order_product_ids",
        "outbound_order_pack_ids", "outbound_order_product_serial_numbers", "picking_PICK",
        "picking_Out", "whole_pallet_picking_id", "partial_pallet_picking_id", "outgoing_picking_lines",
    ],
    "world.depot.outbound.order.product": [
        "outbound_order_id", "project", "project_category_id", "product_id", "package_id",
        "outbound_order_product_serial_numbers",
    ],
    "world.depot.outbound.order.pack.info": ["outbound_order_id", "pack_product_ids"],
    "world.depot.outbound.order.pack.product": ["pack_info_id", "product_id", "lot_id", "uom_id"],
    "world.depot.outbound.order.product.serial.number": [
        "outbound_order_product_id", "outbound_order_id", "project", "picking_PICK", "product_id", "lot_id",
    ],
    "project.project": [
        "category", "owner", "warehouse", "inbound_pick_type", "outbound_pick_type", "partner_id",
        "account_id", "allowed_user_ids",
    ],
    "res.partner": ["parent_id", "child_ids", "category_id", "country_id", "state_id", "commercial_partner_id", "source_project_id"],
    "stock.quant": ["product_id", "location_id", "lot_id", "package_id", "owner_id"],
    "stock.picking": ["picking_type_id", "location_id", "location_dest_id", "partner_id", "move_ids", "move_line_ids", "inbound_order_id", "outbound_order_id"],
    "stock.move": ["picking_id", "product_id", "move_line_ids", "location_id", "location_dest_id", "restrict_partner_id", "inbound_order_product_pallet_id", "outbound_order_product_id"],
    "stock.move.line": ["move_id", "picking_id", "product_id", "lot_id", "location_id", "location_dest_id", "package_id", "result_package_id", "owner_id", "product_uom_id"],
    "stock.location": ["location_id", "child_ids", "warehouse_id", "quant_ids", "location_type", "is_bonded"],
    "stock.warehouse": ["view_location_id", "lot_stock_id", "wh_input_stock_loc_id", "wh_output_stock_loc_id", "in_type_id", "out_type_id", "int_type_id"],
    "stock.lot": ["product_id", "product_uom_id", "quant_ids", "location_id", "bill_of_lading", "cntrno"],
    "stock.quant.package": ["location_id", "owner_id", "quant_ids", "inbound_order_id", "actual_inbound_pallet_id"],
    "product.product": ["product_tmpl_id", "categ_id", "uom_id", "uom_po_id", "stock_quant_ids", "stock_move_ids"],
    "uom.uom": [],
    "stock.production.lot": [],
}


result = {"database": env.cr.dbname, "models": {}}
for model_name, field_names in EDGE_FIELDS.items():
    model = env["ir.model"].search([("model", "=", model_name)], limit=1)
    if not model:
        result["models"][model_name] = {"present": False, "fields": {}}
        continue
    fields = env["ir.model.fields"].search([
        ("model", "=", model_name), ("name", "in", field_names),
    ]) if field_names else env["ir.model.fields"]
    result["models"][model_name] = {
        "present": True,
        "fields": {
            field.name: {
                "type": field.ttype,
                "relation": field.relation or None,
                "related": field.related or None,
                "store": field.store,
            }
            for field in fields.sorted("name")
        },
    }
print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
