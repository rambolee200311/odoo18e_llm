"""Create isolated synthetic M4 TV data through the Odoo ORM shell.

Run only in the existing development database ``odoo18e_llm`` by piping this
file into ``odoo-bin shell -c odoo.conf -d odoo18e_llm``. This creates no stock
pickings, accounting entries, or module changes.
"""

from calendar import monthrange
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path

from odoo import fields


DB_NAME = "odoo18e_llm"
MARKER = "M4TV-20261117-7F2A"
PROJECT_NAMES = [
    f"{MARKER} Hoymiles Europe",
    f"{MARKER} Hoymiles Europe East",
    f"{MARKER} hoymiles Europe South",
    f"{MARKER} PV / North: QA",
    f"{MARKER} PV / North: QA Details",
]
EVIDENCE_DIR = Path("office_engine/docs/verification/M4_TV/evidence")
MANIFEST_PATH = EVIDENCE_DIR / "fixture_manifest.json"


def _qty(value):
    return float(value)


def _line_specs(index, products):
    # The unique widest order has every distinct product, including duplicate
    # and blank codes. No other order has more than four distinct products.
    """处理 `_line_specs` 所标识的输入、状态或结果。参数：`index`：参与该处理的输入值，具体格式沿用现有调用约定。；`products`：参与该处理的输入值，具体格式沿用现有调用约定。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
    if index == 0:
        lines = [
            {"product": p, "quantity": _qty(i + 1)}
            for i, p in enumerate(products)
        ]
        lines.append({"product": products[0], "quantity": 0.5})
        return lines

    # Ten high-volume orders have known ranking values; the last two tie at
    # ranks ten and eleven so the stable tie rule is observable.
    rank_totals = {
        119: 100, 120: 99, 121: 98, 122: 97, 123: 96,
        124: 95, 125: 94, 126: 93, 127: 92, 128: 91, 129: 91,
    }
    if index in rank_totals:
        total = rank_totals[index]
        return [
            {"product": products[0], "quantity": _qty(total - 40)},
            {"product": products[1], "quantity": _qty(40)},
        ]

    if index % 23 == 0:
        return []
    if index % 11 == 1:
        return [
            {"product": products[0], "quantity": 1.25},
            {"product": products[0], "quantity": 2.75},
            {"product": products[1], "quantity": 3.5},
        ]
    if index % 13 == 2:
        return [
            {"product": products[10], "quantity": 4.0},
            {"product": products[11], "quantity": 5.0},
        ]
    if index % 17 == 3:
        return [
            {"product": products[12], "quantity": 0.0},
            {"product": products[13], "quantity": 1.25},
        ]

    count = 1 + (index % 4)
    selected = [products[(index + offset * 3) % 10] for offset in range(count)]
    return [
        {"product": product, "quantity": _qty(0.25 + ((index * 3 + j * 5) % 20))}
        for j, product in enumerate(selected)
    ]


def _month_index():
    """处理 `_month_index` 所标识的输入、状态或结果。返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
    result = []
    for month, count in [(1, 15), (3, 18), (5, 12), (6, 14), (7, 13), (8, 13), (9, 20), (10, 32)]:
        result.extend([month] * count)
    assert len(result) == 137
    return result


def _date_for(index, month):
    day = 1 + ((index * 7) % monthrange(2026, month)[1])
    return date(2026, month, day)


def _order_values(project, index, order_date, products, *, extra_project=False):
    """处理 `_order_values` 所标识的输入、状态或结果。参数：`project`：参与该处理的输入值，具体格式沿用现有调用约定。；`index`：参与该处理的输入值，具体格式沿用现有调用约定。；`order_date`：参与该处理的输入值，具体格式沿用现有调用约定。；`products`：参与该处理的输入值，具体格式沿用现有调用约定。；`extra_project`：参与该处理的输入值，具体格式沿用现有调用约定。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
    lines = _line_specs(index, products)
    if extra_project:
        lines = [] if index == 4 else [
            {"product": products[index % 4], "quantity": _qty(index + 1)},
            {"product": products[(index + 1) % 4], "quantity": _qty(index + 2)},
        ]

    state = "cancel" if index % 13 == 0 else ("new" if index % 4 == 0 else "confirm")
    status = ["planning", "picking", "outbound"][index % 3]
    if not extra_project and 119 <= index <= 129:
        state = "confirm"
        status = "outbound" if index % 2 == 0 else "picking"

    reference = f"M4REF-{MARKER}-P{project.id}-{index:04d}"
    if index % 3 == 0:
        reference += "-ABC"

    if not extra_project and index == 105:
        created = datetime(2026, 10, 1, 12, 0)
        plan_date = date(2026, 10, 20)
    elif not extra_project and index == 106:
        created = datetime(2026, 10, 15, 12, 0)
        plan_date = date(2026, 10, 21)
    elif not extra_project and index == 107:
        created = datetime(2026, 10, 16, 12, 0)
        plan_date = date(2026, 10, 21)
    elif not extra_project and index == 108:
        created = datetime(2026, 10, 30, 12, 0)
        plan_date = date(2026, 10, 19)
    else:
        created = datetime.combine(order_date, datetime.min.time()).replace(hour=12)
        plan_date = order_date + timedelta(days=5)

    return {
        "type": "outbound",
        "date": fields.Date.to_string(order_date),
        "p_date": fields.Date.to_string(plan_date),
        "o_date": fields.Date.to_string(order_date + timedelta(days=1)) if status == "outbound" else False,
        "actual_outbound_datetime": fields.Datetime.to_string(datetime.combine(order_date + timedelta(days=1), datetime.min.time()).replace(hour=12)) if status == "outbound" else False,
        "project": project.id,
        "unload_company": RECIPIENT.id,
        "reference": reference,
        "state": state,
        "status": status,
        "pack_type": "pallet",
        "receivable_state": "draft",
        "is_auto_moves": False,
        "create_date": fields.Datetime.to_string(created),
        "outbound_order_product_ids": [
            (0, 0, {"product_id": line["product"].id, "pallets": 1.0, "quantity": line["quantity"]})
            for line in lines
        ],
    }


try:
    if env.cr.dbname != DB_NAME:
        raise RuntimeError(f"Refusing to write to unexpected database: {env.cr.dbname}")
    if env["project.project"].search([("name", "ilike", MARKER)], limit=1):
        raise RuntimeError(f"Fixture marker already exists: {MARKER}")
    if MANIFEST_PATH.exists():
        raise RuntimeError(f"Fixture manifest already exists: {MANIFEST_PATH}")

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    owner = env["res.partner"].with_context(tracking_disable=True).create({
        "name": f"{MARKER} Synthetic Owner", "company_type": "company",
    })
    RECIPIENT = env["res.partner"].with_context(tracking_disable=True).create({
        "name": f"{MARKER} Synthetic Recipient", "company_type": "company",
    })
    category = env["product.category"].create({"name": f"{MARKER} Synthetic Category"})
    uom = env.ref("uom.product_uom_unit")

    product_specs = [
        ("SKU-001", "Solar Panel Alpha"),
        ("SKU-002", "Inverter Beta"),
        ("SKU-003", "Battery Gamma"),
        ("SKU-004", "Cable Delta"),
        ("SKU-005", "Controller Epsilon"),
        ("SKU-006", "Mount Zeta"),
        ("SKU-007", "Sensor Eta"),
        ("SKU-008", "Gateway Theta"),
        ("SKU-009", "Module Iota"),
        ("SKU-010", "Spare Kappa"),
        ("DUP-700", "Cable Red"),
        ("DUP-700", "Cable Blue"),
        (False, "Uncoded Board A"),
        (False, "Uncoded Board B"),
    ]
    templates = []
    products = []
    for code, label in product_specs:
        template = env["product.template"].with_context(tracking_disable=True).create({
            "name": f"{MARKER} {label}",
            "type": "consu",
            "categ_id": category.id,
            "default_code": code,
            "tracking": "none",
            "uom_id": uom.id,
            "uom_po_id": uom.id,
        })
        templates.append(template)
        products.append(template.product_variant_id)

    projects = []
    for name in PROJECT_NAMES:
        project = env["project.project"].with_context(tracking_disable=True).create({
            "name": name,
            "owner": owner.id,
            "category": category.id,
        })
        projects.append(project)

    order_model = env["world.depot.outbound.order"].with_context(
        tracking_disable=True, mail_create_nolog=True, mail_notrack=True,
    )
    order_ids = []
    main_months = _month_index()
    oct_start = 105
    order_model_class = type(order_model)
    original_log_access = order_model_class._log_access
    order_model_class._log_access = False
    try:
        for index, month in enumerate(main_months):
            order_date = _date_for(index, month)
            values = _order_values(projects[0], index, order_date, products)
            values.update({"create_uid": env.uid, "write_uid": env.uid, "write_date": fields.Datetime.to_string(fields.Datetime.now())})
            order = order_model.create(values)
            order_ids.append(order.id)

        extra_ids = []
        for project_index, project in enumerate(projects[1:], start=1):
            for local_index in range(5):
                index = project_index * 10 + local_index
                order_date = date(2026, 10, 2 + local_index)
                values = _order_values(project, index, order_date, products, extra_project=True)
                values.update({"create_uid": env.uid, "write_uid": env.uid, "write_date": fields.Datetime.to_string(fields.Datetime.now())})
                order = order_model.create(values)
                extra_ids.append(order.id)
    finally:
        order_model_class._log_access = original_log_access

    all_order_ids = order_ids + extra_ids
    created_orders = env["world.depot.outbound.order"].browse(all_order_ids)
    order_rows = []
    for order in created_orders.sorted("id"):
        order_rows.append({
            "id": order.id,
            "billno": order.billno,
            "reference": order.reference,
            "date": fields.Date.to_string(order.date),
            "create_date": fields.Datetime.to_string(order.create_date),
            "p_date": fields.Date.to_string(order.p_date) if order.p_date else None,
            "o_date": fields.Date.to_string(order.o_date) if order.o_date else None,
            "state": order.state,
            "status": order.status,
            "project_id": order.project.id,
            "project_name": order.project.name,
            "owner_id": order.owner.id,
            "owner_name": order.owner.name,
            "recipient_id": order.unload_company.id,
            "recipient_name": order.unload_company.name,
            "lines": [{
                "id": line.id,
                "product_id": line.product_id.id,
                "product_name": line.product_id.name,
                "product_code": line.product_id.default_code or None,
                "quantity": line.quantity,
            } for line in order.outbound_order_product_ids.sorted("id")],
        })

    product_rows = [{
        "template_id": template.id,
        "product_id": template.product_variant_id.id,
        "name": template.name,
        "default_code": template.default_code or None,
        "category_id": template.categ_id.id,
    } for template in templates]
    snapshot_bytes = json.dumps(order_rows, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    manifest = {
        "database": DB_NAME,
        "odoo_version": "18.0+e-20250619",
        "marker": MARKER,
        "created_by": env.user.name,
        "created_at": fields.Datetime.to_string(fields.Datetime.now()),
        "projects": [{"id": project.id, "name": project.name} for project in projects],
        "owner": {"id": owner.id, "name": owner.name},
        "recipient": {"id": RECIPIENT.id, "name": RECIPIENT.name},
        "category_id": category.id,
        "products": product_rows,
        "main_project_order_ids": order_ids,
        "other_project_order_ids": extra_ids,
        "expected_counts": {
            "projects": len(projects),
            "orders": len(all_order_ids),
            "main_project_orders": len(order_ids),
            "lines": sum(len(row["lines"]) for row in order_rows),
        },
        "source_snapshot_sha256": sha256(snapshot_bytes).hexdigest(),
        "records": order_rows,
        "cleanup_ids": {
            "orders": all_order_ids,
            "product_templates": [template.id for template in templates],
            "projects": [project.id for project in projects],
            "partners": [owner.id, RECIPIENT.id],
            "product_category": category.id,
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    env.cr.commit()
    print("M4TV_FIXTURE_CREATED", json.dumps(manifest["expected_counts"], sort_keys=True))
    print("M4TV_SOURCE_SNAPSHOT_SHA256", manifest["source_snapshot_sha256"])
    print("M4TV_MANIFEST", str(MANIFEST_PATH))
except Exception:
    env.cr.rollback()
    raise
