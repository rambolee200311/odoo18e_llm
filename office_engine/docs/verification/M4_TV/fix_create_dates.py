"""Correct synthetic log-access dates after ORM create and refresh the Oracle."""

from calendar import monthrange
from datetime import date, datetime
from hashlib import sha256
import json
from pathlib import Path

from odoo import fields


DB_NAME = "odoo18e_llm"
MARKER = "M4TV-20261117-7F2A"
MANIFEST_PATH = Path("office_engine/docs/verification/M4_TV/evidence/fixture_manifest.json")


def month_index():
    """处理 `month_index` 所标识的输入、状态或结果。返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
    months = []
    for month, count in [(1, 15), (3, 18), (5, 12), (6, 14), (7, 13), (8, 13), (9, 20), (10, 32)]:
        months.extend([month] * count)
    return months


def order_date(index, month):
    """处理 `order_date` 所标识的输入、状态或结果。参数：`index`：参与该处理的输入值，具体格式沿用现有调用约定。；`month`：参与该处理的输入值，具体格式沿用现有调用约定。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
    day = 1 + ((index * 7) % monthrange(2026, month)[1])
    return date(2026, month, day)


if env.cr.dbname != DB_NAME:
    raise RuntimeError(f"Refusing to write to unexpected database: {env.cr.dbname}")
manifest = json.loads(MANIFEST_PATH.read_text())
if manifest.get("database") != DB_NAME or manifest.get("marker") != MARKER:
    raise RuntimeError("Fixture manifest does not match this database and marker")

main_ids = manifest["main_project_order_ids"]
extra_ids = manifest["other_project_order_ids"]
main = env["world.depot.outbound.order"].browse(main_ids).exists()
extra = env["world.depot.outbound.order"].browse(extra_ids).exists()
if len(main) != 137 or len(extra) != 20:
    raise RuntimeError("Unexpected fixture order count")
if any(not order.project.name.startswith(MARKER) for order in main | extra):
    raise RuntimeError("Refusing to update a record outside the synthetic marker")

prior_digest = manifest["source_snapshot_sha256"]
months = month_index()
special_create_dates = {
    105: datetime(2026, 10, 1, 12, 0),
    106: datetime(2026, 10, 15, 12, 0),
    107: datetime(2026, 10, 16, 12, 0),
    108: datetime(2026, 10, 30, 12, 0),
}
order_model_class = type(env["world.depot.outbound.order"])
original_log_access = order_model_class._log_access
order_model_class._log_access = False
try:
    for index, order_id in enumerate(main_ids):
        expected_date = order_date(index, months[index])
        created = special_create_dates.get(
            index, datetime.combine(expected_date, datetime.min.time()).replace(hour=12)
        )
        env["world.depot.outbound.order"].browse(order_id).write({
            "create_date": fields.Datetime.to_string(created),
            "write_uid": env.uid,
            "write_date": fields.Datetime.to_string(fields.Datetime.now()),
        })

    for offset, order_id in enumerate(extra_ids):
        local_index = offset % 5
        created = datetime(2026, 10, 2 + local_index, 12, 0)
        env["world.depot.outbound.order"].browse(order_id).write({
            "create_date": fields.Datetime.to_string(created),
            "write_uid": env.uid,
            "write_date": fields.Datetime.to_string(fields.Datetime.now()),
        })
finally:
    order_model_class._log_access = original_log_access

orders = (main | extra).exists().sorted("id")
rows = []
for order in orders:
    rows.append({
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

snapshot = json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
manifest["records"] = rows
manifest["source_snapshot_sha256_before_create_date_correction"] = prior_digest
manifest["source_snapshot_sha256"] = sha256(snapshot).hexdigest()
manifest["fixture_adjustment"] = {
    "reason": "Odoo overrides create_date supplied to create(); synthetic log-access timestamps were corrected with ORM write before Agent runs.",
    "corrected_at": fields.Datetime.to_string(fields.Datetime.now()),
    "special_create_date_boundaries": {
        str(index): fields.Datetime.to_string(value)
        for index, value in special_create_dates.items()
    },
}
MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
env.cr.commit()

print("M4TV_CREATE_DATE_CORRECTION", json.dumps({
    "records": len(orders),
    "new_source_snapshot_sha256": manifest["source_snapshot_sha256"],
    "boundaries": [(i, fields.Datetime.to_string(env["world.depot.outbound.order"].browse(main_ids[i]).create_date)) for i in range(105, 109)],
}, sort_keys=True))
