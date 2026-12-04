"""以普通验收用户读取单张出库订单，保存 HVR-07 独立 Oracle 证据。"""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path.cwd() / "office_engine/docs/implementation/evidence/CC-M4-08/HVR07_AFTER_ACL_20261203"
ORDER_NUMBER = "OO202611092750"
USER_ID = 2


def _value(record, field_name):
    """读取字段值并将 Odoo 记录集转为只含 ID 与名称的结构。"""
    value = record[field_name]
    if getattr(value, "_name", None):
        if getattr(value, "_ids", None) is None:
            return str(value)
        return [{"id": row.id, "display_name": row.display_name} for row in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def run(env):
    """通过 ORM、以 uid=2 读取订单及其关系记录，不使用 sudo。"""
    if env.cr.dbname != "odoo18e_llm":
        raise RuntimeError("拒绝在非验收开发库执行 Oracle 查询。")
    user_env = env(user=USER_ID)
    order_model = user_env["world.depot.outbound.order"]
    order = order_model.search([("billno", "=", ORDER_NUMBER)], limit=2)
    if len(order) != 1:
        raise RuntimeError(f"订单唯一性校验失败：找到 {len(order)} 条。")

    root_fields = [
        "id", "billno", "reference", "date", "o_date", "p_date",
        "unload_company", "delivery_company", "delivery_partner_id",
        "delivery_street", "delivery_street2", "delivery_city", "delivery_zip",
        "delivery_country_id", "delivery_phone", "delivery_mobile", "delivery_number",
        "plate_number", "delivery_method", "picking_Out", "warehouse", "state", "status",
        "outbound_order_product_ids", "outbound_order_pack_ids",
    ]
    root = {name: _value(order, name) for name in root_fields if name in order_model._fields}

    line_model = user_env["world.depot.outbound.order.product"]
    lines = order.outbound_order_product_ids
    line_fields = [
        "id", "product_id", "quantity", "pallets", "weight_subtotal", "gross_weight",
        "remark", "un_number", "adr", "pallet_no", "default_code", "weight",
    ]
    line_data = []
    for line in lines:
        data = {name: _value(line, name) for name in line_fields if name in line_model._fields}
        if line.product_id:
            product = line.product_id
            data["product_facts"] = {
                field: _value(product, field)
                for field in ["id", "name", "default_code", "weight", "is_dg", "un_code", "uom_id"]
                if field in product._fields
            }
        line_data.append(data)

    pack_model = user_env["world.depot.outbound.order.pack.info"]
    pack_product_model = user_env["world.depot.outbound.order.pack.product"]
    packs = order.outbound_order_pack_ids
    pack_fields = [
        "id", "pack_number", "count", "pack_owner", "length", "width", "height",
        "volume", "gross_weight", "net_weight", "tare_weight", "product_description",
        "remark", "is_loaded", "loading_date", "pack_product_ids",
    ]
    pack_data = []
    for pack in packs:
        item = {name: _value(pack, name) for name in pack_fields if name in pack_model._fields}
        pack_products = pack.pack_product_ids
        children = []
        for product_line in pack_products:
            child = {
                name: _value(product_line, name)
                for name in ["id", "product_id", "quantity", "weight", "total_weight", "uom_id"]
                if name in pack_product_model._fields
            }
            if product_line.product_id:
                p = product_line.product_id
                child["product_facts"] = {
                    name: _value(p, name)
                    for name in ["id", "name", "default_code", "weight", "is_dg", "un_code", "uom_id"]
                    if name in p._fields
                }
            children.append(child)
        item["pack_products"] = children
        pack_data.append(item)

    picking = order.picking_Out if "picking_Out" in order_model._fields else False
    picking_data = []
    if picking:
        for record in picking:
            picking_data.append({
                name: _value(record, name)
                for name in ["id", "name", "date_done", "scheduled_date", "partner_id", "origin", "location_id", "location_dest_id"]
                if name in record._fields
            })

    result = {
        "database": env.cr.dbname,
        "user_id": USER_ID,
        "used_sudo": False,
        "order_number": ORDER_NUMBER,
        "acl": {
            "order_read": order_model.check_access_rights("read", raise_exception=False),
            "order_product_read": line_model.check_access_rights("read", raise_exception=False),
            "pack_info_read": pack_model.check_access_rights("read", raise_exception=False),
            "pack_product_read": pack_product_model.check_access_rights("read", raise_exception=False),
        },
        "root": root,
        "order_line_count": len(lines),
        "order_lines": line_data,
        "package_count": len(packs),
        "packages": pack_data,
        "picking": picking_data,
    }
    target = ROOT / "oracle_result.json"
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({
        "saved": str(target),
        "database": env.cr.dbname,
        "user_id": USER_ID,
        "acl": result["acl"],
        "order_id": order.id,
        "line_count": len(lines),
        "package_count": len(packs),
        "pack_product_count": sum(len(package.pack_product_ids) for package in packs),
        "picking_count": len(picking_data),
    }, ensure_ascii=False))


run(env)
