"""以普通 Odoo ORM 用户只读准备十项 PVT 的独立 Oracle 数据。"""

import hashlib
import json
import os
import stat
from collections import defaultdict
from pathlib import Path


ROOT = Path("office_engine/docs/verification/evidence/PVT_20261203").resolve()
DB = "odoo18e_llm"
UID = 2


def _txt(record, field):
    """以可见名称读取关联字段，空关联返回空值。"""
    value = record[field]
    if not value:
        return ""
    return value.display_name if getattr(value, "_name", False) else value


def _write_json(path, value):
    """将 Oracle 结果保存在仅当前用户可访问的本地证据目录。"""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)


def run(env):
    """读取各任务的真实来源记录并保存 Oracle，不写入业务模型。"""
    if env.cr.dbname != DB:
        raise RuntimeError("拒绝在非指定测试库准备 Oracle。")
    u = env(user=UID)
    oracle = {"database": DB, "uid": UID, "used_sudo": False, "scopes": {}}

    # PVT-01：客户现有订单或库存中出现的有效产品变体，按产品编码去重。
    customer = u["res.partner"].browse(36)
    product_by_id = {}
    for model_name, line_field in [
        ("world.depot.inbound.order", "inbound_order_product_ids"),
        ("world.depot.outbound.order", "outbound_order_product_ids"),
    ]:
        orders = u[model_name].search([("owner", "=", customer.id)])
        for order in orders:
            for line in order[line_field]:
                if line.product_id and line.product_id.active:
                    product_by_id[line.product_id.id] = line.product_id
    customer_quants = u["stock.quant"].search([("owner_id", "=", customer.id), ("quantity", ">", 0)])
    for quant in customer_quants:
        if quant.product_id and quant.product_id.active:
            product_by_id[quant.product_id.id] = quant.product_id
    product_rows = []
    for product in sorted(product_by_id.values(), key=lambda row: (row.default_code or "", row.id)):
        product_rows.append({
            "record_id": product.id,
            "product_code": product.default_code or "",
            "product_name": product.name or "",
            "category": _txt(product, "categ_id"),
            "uom": _txt(product, "uom_id"),
            "barcode": product.barcode or "",
            "weight": product.weight or 0.0,
            "volume": product.volume or 0.0,
            "hs_code": product.hs_code or "",
        })
    oracle["scopes"]["PVT-01"] = {"customer": customer.display_name, "rows": product_rows}

    # PVT-02/04/08/10：Sunwoda 当前在库快照；不将此快照冒充历史快照。
    sunwoda = u["res.partner"].browse(1487)
    quants = u["stock.quant"].search([
        ("owner_id", "=", sunwoda.id), ("quantity", ">", 0), ("location_id.usage", "=", "internal")
    ], order="product_id, lot_id, package_id, location_id, id")
    inventory_rows = []
    for quant in quants:
        product = quant.product_id
        location = quant.location_id
        warehouse = location.warehouse_id if "warehouse_id" in location._fields else False
        inventory_rows.append({
            "quant_id": quant.id,
            "product_id": product.id if product else None,
            "product_code": (product.default_code or "") if product else "",
            "product_name": (product.name or "") if product else "",
            "product_category": _txt(product, "categ_id") if product else "",
            "uom_id": product.uom_id.id if product and product.uom_id else None,
            "uom": _txt(product, "uom_id") if product else "",
            "warehouse": _txt(warehouse, "name") if warehouse else "",
            "location": location.complete_name if location else "",
            "package_id": quant.package_id.id if quant.package_id else None,
            "package": _txt(quant, "package_id"),
            "lot_id": quant.lot_id.id if quant.lot_id else None,
            "lot": _txt(quant, "lot_id"),
            "expiration_date": str(quant.expiration_date or (quant.lot_id.expiration_date if quant.lot_id else "") or ""),
            "quantity": quant.quantity,
        })
    inventory_sums = defaultdict(float)
    for row in inventory_rows:
        inventory_sums[(row["product_id"], row["uom_id"])] += row["quantity"]
    oracle["scopes"]["PVT-02"] = {
        "customer": sunwoda.display_name,
        "rows": inventory_rows,
        "product_totals": [
            {"product_id": k[0], "uom_id": k[1], "quantity": v}
            for k, v in sorted(inventory_sums.items())
        ],
    }

    # PVT-03：十一月确认的普通订单；测试项目按项目名称明确含 test 的记录排除。
    pvt03 = {"period": ["2026-11-01", "2026-12-01"], "inbound": [], "outbound": []}
    for model_name, target, order_type in [
        ("world.depot.inbound.order", "inbound", "inbound"),
        ("world.depot.outbound.order", "outbound", "outbound"),
    ]:
        dt_field = "date"
        rows = u[model_name].search([
            (dt_field, ">=", "2026-11-01"), (dt_field, "<", "2026-12-01"),
            ("state", "=", "confirm"), ("type", "=", order_type),
        ], order=f"{dt_field}, id")
        for order in rows:
            project_name = order.project.display_name if order.project else ""
            if "test" in project_name.casefold() or "测试" in project_name:
                continue
            pvt03[target].append({
                "record_id": order.id,
                "customer": _txt(order, "owner"),
                "order_number": order.billno or "",
                "order_date": str(order.date or ""),
                "reference": order.reference or "",
                "project": project_name,
            })
    customer_counts = defaultdict(lambda: {"inbound": 0, "outbound": 0})
    for kind in ("inbound", "outbound"):
        for row in pvt03[kind]:
            customer_counts[row["customer"]][kind] += 1
    pvt03["summary"] = [
        {"customer": name, **counts, "total": counts["inbound"] + counts["outbound"]}
        for name, counts in sorted(customer_counts.items(), key=lambda item: (-sum(item[1].values()), item[0]))
    ]
    oracle["scopes"]["PVT-03"] = pvt03

    # PVT-04：保存截止日附近的移动历史，用于独立判断能否重建而非假定可重建。
    lot_ids = [row["lot_id"] for row in inventory_rows if row["lot_id"]]
    moves = u["stock.move.line"].search([
        ("lot_id", "in", lot_ids), ("state", "=", "done"), ("date", "<=", "2026-12-03 23:59:59")
    ], order="date, id") if lot_ids else u["stock.move.line"].browse()
    move_rows = []
    for line in moves:
        move_rows.append({
            "record_id": line.id,
            "lot_id": line.lot_id.id if line.lot_id else None,
            "product_id": line.product_id.id if line.product_id else None,
            "product_code": line.product_id.default_code if line.product_id else "",
            "quantity": line.quantity,
            "date": str(line.date or ""),
            "source_location": line.location_id.complete_name if line.location_id else "",
            "destination_location": line.location_dest_id.complete_name if line.location_dest_id else "",
            "source_usage": line.location_id.usage if line.location_id else "",
            "destination_usage": line.location_dest_id.usage if line.location_dest_id else "",
            "owner": _txt(line, "owner_id"),
            "package": _txt(line, "package_id"),
            "result_package": _txt(line, "result_package_id"),
            "picking": _txt(line, "picking_id"),
        })
    package_rows = []
    package_ids = [row["package_id"] for row in inventory_rows if row["package_id"]]
    packages = u["stock.quant.package"].browse(package_ids).exists()
    for package in packages:
        package_rows.append({
            "package_id": package.id,
            "name": package.name,
            "inbound_order": _txt(package, "inbound_order_id"),
            "inbound_order_date": str(package.inbound_order_id.i_date or package.inbound_order_id.date or "") if package.inbound_order_id else "",
            "actual_inbound_pallet": _txt(package, "actual_inbound_pallet_id"),
            "owner": _txt(package, "owner_id"),
            "location": _txt(package, "location_id"),
        })
    oracle["scopes"]["PVT-04"] = {
        "as_of": "2026-11-30",
        "current_inventory_snapshot": inventory_rows,
        "current_snapshot_read_at": "2026-12-03",
        "related_done_moves": move_rows,
        "packages": package_rows,
    }

    # PVT-05：SolaX 客户，订单日期筛选；入库按子级产品数量乘父级托盘数核算。
    solax = u["res.partner"].browse(118)
    pvt05 = {"customer": solax.display_name, "inbound_orders": [], "outbound_orders": [], "product_rows": [], "monthly_summary": []}
    amounts = defaultdict(float)
    monthly_order_counts = defaultdict(lambda: {"inbound_orders": set(), "outbound_orders": set()})
    for model_name, target, kind, linefield in [
        ("world.depot.inbound.order", "inbound_orders", "inbound", "inbound_order_product_ids"),
        ("world.depot.outbound.order", "outbound_orders", "outbound", "outbound_order_product_ids"),
    ]:
        orders = u[model_name].search([
            ("owner", "=", solax.id), ("date", ">=", "2026-06-01"), ("date", "<", "2026-10-01"),
            ("state", "=", "confirm"), ("type", "=", kind),
        ], order="date, id")
        for order in orders:
            month = str(order.date)[:7]
            monthly_order_counts[month][target].add(order.id)
            order_row = {
                "record_id": order.id,
                "order_number": order.billno or "",
                "reference": order.reference or "",
                "date": str(order.date or ""),
                "project": order.project.display_name if order.project else "",
                "type": order.type,
                "lines": [],
            }
            for parent_line in order[linefield]:
                if kind == "inbound":
                    child_lines = parent_line.inbound_order_product_pallet_ids
                    for child in child_lines:
                        if not child.product_id:
                            continue
                        quantity = (child.quantity or 0.0) * (parent_line.pallets or 0.0)
                        line = {
                            "parent_line_id": parent_line.id,
                            "child_line_id": child.id,
                            "product_id": child.product_id.id,
                            "product_code": child.product_id.default_code or "",
                            "product_name": child.product_id.name or "",
                            "quantity_each_pallet": child.quantity or 0.0,
                            "pallet_count": parent_line.pallets or 0.0,
                            "product_quantity": quantity,
                        }
                        order_row["lines"].append(line)
                        amounts[(month, line["product_id"], line["product_code"], line["product_name"], "inbound")] += quantity
                else:
                    product = parent_line.product_id
                    if not product:
                        continue
                    quantity = parent_line.quantity or 0.0
                    line = {
                        "parent_line_id": parent_line.id,
                        "product_id": product.id,
                        "product_code": product.default_code or parent_line.default_code or "",
                        "product_name": product.name or "",
                        "product_quantity": quantity,
                    }
                    order_row["lines"].append(line)
                    amounts[(month, line["product_id"], line["product_code"], line["product_name"], "outbound")] += quantity
            pvt05[target].append(order_row)
    for (month, product_id, code, name, kind), quantity in amounts.items():
        pvt05["product_rows"].append({"month": month, "product_id": product_id, "product_code": code, "product_name": name, "kind": kind, "quantity": quantity})
    agg = defaultdict(lambda: {"inbound": 0.0, "outbound": 0.0})
    for row in pvt05["product_rows"]:
        agg[(row["month"], row["product_id"], row["product_code"], row["product_name"])][row["kind"]] += row["quantity"]
    pvt05["monthly_summary"] = [
        {"month": k[0], "product_id": k[1], "product_code": k[2], "product_name": k[3],
         "inbound_quantity": v["inbound"], "outbound_quantity": v["outbound"],
         "balance_quantity": v["inbound"] - v["outbound"]}
        for k, v in sorted(agg.items(), key=lambda item: (item[0][0], item[0][2], item[0][1]))
    ]
    pvt05["monthly_order_counts"] = [
        {"month": month, "inbound_order_count": len(counts["inbound_orders"]), "outbound_order_count": len(counts["outbound_orders"])}
        for month, counts in sorted(monthly_order_counts.items())
    ]
    oracle["scopes"]["PVT-05"] = pvt05

    # PVT-06/07：确定的出库单据、产品包装信息与危品字段。
    for pvt_id, order_id in [("PVT-06", 3308), ("PVT-07", 3298)]:
        order = u["world.depot.outbound.order"].browse(order_id)
        lines = []
        for line in order.outbound_order_product_ids:
            product = line.product_id
            lines.append({
                "line_id": line.id,
                "product_id": product.id if product else None,
                "product_code": product.default_code if product else "",
                "product_name": product.name if product else "",
                "quantity": line.quantity,
                "product_weight": product.weight if product else None,
                "product_volume": product.volume if product else None,
                "product_hs_code": product.hs_code if product else "",
                "adr_packing_group": getattr(product, "adr_packing_group", "") if product else "",
                "product_description": getattr(product, "product_description", "") if product else "",
                "gross_weight": line.gross_weight,
                "dimensions": line.pallet_dimensions,
            })
        packages = [{
            "id": pack.id, "number": pack.pack_number, "type": pack.pack_owner,
            "gross_weight": pack.gross_weight, "net_weight": pack.net_weight,
            "tare_weight": pack.tare_weight, "volume": pack.volume,
            "dimensions": getattr(pack, "dimensions", ""), "description": pack.product_description,
            "children": [{"product_id": child.product_id.id if child.product_id else None,
                          "product_code": child.product_id.default_code if child.product_id else "",
                          "product_name": child.product_id.name if child.product_id else "",
                          "quantity": child.quantity, "weight": child.weight, "total_weight": child.total_weight}
                         for child in pack.pack_product_ids],
        } for pack in order.outbound_order_pack_ids]
        oracle["scopes"][pvt_id] = {
            "order_id": order.id,
            "order_number": order.billno,
            "customer": _txt(order, "owner"),
            "project": _txt(order, "project"),
            "reference": order.reference,
            "date": str(order.date or ""),
            "state": order.state,
            "type": order.type,
            "lines": lines,
            "packages": packages,
        }

    _write_json(ROOT / "oracle_expected.json", oracle)
    print(json.dumps({
        "database": DB,
        "uid": UID,
        "pvt01_products": len(product_rows),
        "pvt02_quants": len(inventory_rows),
        "pvt03_inbound": len(pvt03["inbound"]),
        "pvt03_outbound": len(pvt03["outbound"]),
        "pvt05_inbound_orders": len(pvt05["inbound_orders"]),
        "pvt05_outbound_orders": len(pvt05["outbound_orders"]),
        "pvt05_product_month_rows": len(pvt05["monthly_summary"]),
        "pvt04_move_rows": len(move_rows),
        "pvt04_packages": len(package_rows),
    }, ensure_ascii=False, indent=2))


run(env)
