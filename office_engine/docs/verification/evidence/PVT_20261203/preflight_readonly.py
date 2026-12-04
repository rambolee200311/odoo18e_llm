"""以普通用户只读盘点 PVT 样本选择所需的数据覆盖情况。"""

from __future__ import annotations

import json
from collections import defaultdict


def _field_info(model, names):
    """返回指定字段的类型、关联模型和标签，供测试 Oracle 选择样本。"""
    return {
        name: {
            "type": model._fields[name].type,
            "relation": getattr(model._fields[name], "comodel_name", None),
            "label": model._fields[name].string,
        }
        for name in names
        if name in model._fields
    }


def run(env):
    """通过 UID 2 只读汇总客户库存及订单月份覆盖，不写业务数据。"""
    if env.cr.dbname != "odoo18e_llm":
        raise RuntimeError("拒绝在指定开发数据库之外运行 PVT 预检查。")
    user_env = env(user=2)
    result = {"database": env.cr.dbname, "uid": user_env.uid, "used_sudo": False, "models": {}}

    partner_model = user_env["res.partner"]
    result["models"]["res.partner"] = {
        "fields": _field_info(partner_model, [
            "name", "is_company", "active", "customer_rank", "supplier_rank", "owner_id", "parent_id",
        ]),
    }

    for model_name, field_names in {
        "product.template": ["name", "default_code", "active", "categ_id", "uom_id", "barcode", "weight", "volume", "hs_code", "owner_id", "partner_id", "customer_id"],
        "product.product": ["name", "default_code", "active", "product_tmpl_id", "categ_id", "uom_id", "barcode", "weight", "volume", "hs_code"],
        "world.depot.inbound.order": ["billno", "owner", "partner_id", "project", "i_date", "date", "state", "status", "type", "inbound_order_product_ids", "products_pallet_ids"],
        "world.depot.outbound.order": ["billno", "owner", "partner_id", "project", "o_date", "date", "state", "status", "type", "outbound_order_product_ids", "outbound_order_pack_ids"],
        "stock.quant": ["product_id", "location_id", "lot_id", "package_id", "owner_id", "quantity", "reserved_quantity"],
        "stock.move.line": ["product_id", "lot_id", "package_id", "result_package_id", "owner_id", "quantity", "product_uom_id", "date", "state", "picking_id"],
        "stock.lot": ["name", "product_id", "expiration_date", "create_date", "location_id"],
        "stock.quant.package": ["name", "location_id", "owner_id", "quant_ids", "inbound_order_id", "actual_inbound_pallet_id"],
    }.items():
        model = user_env[model_name]
        result["models"][model_name] = {
            "fields": _field_info(model, field_names),
            "read_access": model.check_access_rights("read", raise_exception=False),
        }

    candidates = partner_model.search([("is_company", "=", True), ("active", "=", True)], order="name")
    quant_model = user_env["stock.quant"]
    positive_quants = quant_model.search([("quantity", ">", 0), ("owner_id", "!=", False)])
    by_owner = defaultdict(lambda: {"quant_rows": 0, "product_ids": set(), "lot_ids": set(), "package_ids": set(), "quantity": 0.0})
    for quant in positive_quants:
        slot = by_owner[quant.owner_id.id]
        slot["quant_rows"] += 1
        slot["product_ids"].add(quant.product_id.id)
        if quant.lot_id:
            slot["lot_ids"].add(quant.lot_id.id)
        if quant.package_id:
            slot["package_ids"].add(quant.package_id.id)
        slot["quantity"] += quant.quantity

    inbound_model = user_env["world.depot.inbound.order"]
    outbound_model = user_env["world.depot.outbound.order"]
    date_field_in = "i_date" if "i_date" in inbound_model._fields else "date"
    date_field_out = "o_date" if "o_date" in outbound_model._fields else "date"
    date_from, date_to = "2026-06-01", "2026-10-01"
    inbound_domain = [(date_field_in, ">=", date_from), (date_field_in, "<", date_to)]
    outbound_domain = [(date_field_out, ">=", date_from), (date_field_out, "<", date_to)]
    inbound = inbound_model.search(inbound_domain)
    outbound = outbound_model.search(outbound_domain)
    order_stats = defaultdict(lambda: {"inbound": 0, "outbound": 0, "in_ids": [], "out_ids": []})
    for order in inbound:
        partner = getattr(order, "owner", False) or getattr(order, "partner_id", False)
        if partner:
            slot = order_stats[partner.id]
            slot["inbound"] += 1
            slot["in_ids"].append(order.id)
    for order in outbound:
        partner = getattr(order, "owner", False) or getattr(order, "partner_id", False)
        if partner:
            slot = order_stats[partner.id]
            slot["outbound"] += 1
            slot["out_ids"].append(order.id)

    # 只检查本轮日期范围内已读取的订单，避免扫描全部历史包装记录。
    packed_orders = outbound.filtered(lambda order: bool(order.outbound_order_pack_ids))
    inbound_dates = {}
    for partner_id, stats in order_stats.items():
        stats["dated_inbound_ids"] = stats["in_ids"]
        stats["dated_outbound_ids"] = stats["out_ids"]
        del stats["in_ids"]
        del stats["out_ids"]
        partner = partner_model.browse(partner_id)
        stats["partner_name"] = partner.display_name
        stats["positive_quant_owner"] = partner_id in by_owner

    result["sample_customers"] = []
    for partner in candidates:
        stock = by_owner.get(partner.id, {"quant_rows": 0, "product_ids": set(), "lot_ids": set(), "package_ids": set(), "quantity": 0.0})
        stats = order_stats.get(partner.id, {"inbound": 0, "outbound": 0})
        if not stock["quant_rows"] and not stats["inbound"] and not stats["outbound"]:
            continue
        result["sample_customers"].append({
            "id": partner.id,
            "name": partner.display_name,
            "customer_rank": partner.customer_rank,
            "positive_quant_rows": stock["quant_rows"],
            "distinct_products": len(stock["product_ids"]),
            "distinct_lots": len(stock["lot_ids"]),
            "distinct_packages": len(stock["package_ids"]),
            "quantity_total_by_owner_scope": stock["quantity"],
            "inbound_orders_jun_sep": stats.get("inbound", 0),
            "outbound_orders_jun_sep": stats.get("outbound", 0),
            "inbound_order_ids": stats.get("dated_inbound_ids", [])[:50],
            "outbound_order_ids": stats.get("dated_outbound_ids", [])[:50],
        })

    result["outbound_pack_sample"] = []
    for order in packed_orders[:15]:
        partner = getattr(order, "owner", False) or getattr(order, "partner_id", False)
        result["outbound_pack_sample"].append({
            "order_id": order.id,
            "order_number": getattr(order, "billno", False),
            "partner_id": partner.id if partner else False,
            "partner_name": partner.display_name if partner else False,
            "date": str(getattr(order, date_field_out, False) or ""),
            "pack_count": len(order.outbound_order_pack_ids) if "outbound_order_pack_ids" in order._fields else False,
            "product_line_count": len(order.outbound_order_product_ids) if "outbound_order_product_ids" in order._fields else False,
        })

    output = "/Users/lijianqiang/Documents/odoo18e_llm/office_engine/docs/verification/evidence/PVT_20261203/preflight_readonly.json"
    with open(output, "w", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, default=str)
        stream.write("\n")
    print(json.dumps({
        "database": result["database"],
        "uid": result["uid"],
        "model_access": {key: item.get("read_access") for key, item in result["models"].items()},
        "sample_customers": result["sample_customers"],
        "outbound_pack_sample": result["outbound_pack_sample"],
        "output": output,
    }, ensure_ascii=False, indent=2, default=str))


run(env)
