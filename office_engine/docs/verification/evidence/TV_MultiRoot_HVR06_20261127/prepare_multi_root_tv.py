"""准备多根嵌套 JSON TV 的 Collector 数据与独立 ORM 原始 Oracle。

本脚本在现有开发库的 Odoo shell 中运行。它只执行普通 ORM 读取、复用
Dataset Collector 分别收集两个根，并将未加工的 Collector 根/关系结构包入
单个通用文件。Oracle 仅保存原始记录，不在发送给 Provider 前计算业务汇总。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from odoo.addons.office_engine_m3.services.dataset_collector import collect_export_dataset


ROOT = Path("office_engine/docs/verification/evidence/TV_MultiRoot_HVR06_20261127")
DATE_FROM = "2026-06-01"
DATE_UNTIL = "2026-10-01"
EXPECTED_COUNTS = {
    "world.depot.inbound.order": (225, 354),
    "world.depot.outbound.order": (619, 1174),
}


def _sha256(content: bytes) -> str:
    """返回字节内容的 SHA-256。"""
    return hashlib.sha256(content).hexdigest()


def _write_json(path: Path, value) -> bytes:
    """以稳定紧凑格式保存 TV JSON，并限制文件访问权限。"""
    content = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
        default=str,
    ).encode("utf-8")
    path.write_bytes(content)
    path.chmod(0o600)
    return content


def _many2one_id(value):
    """读取 ORM read() 返回的 Many2one ID；空关系返回 None。"""
    if value in (False, None):
        return None
    if isinstance(value, (tuple, list)) and value and type(value[0]) is int:
        return value[0]
    raise ValueError("Unexpected Many2one representation in ORM result")


def _registry_relation(model, name, field_type, comodel, inverse=None):
    """用 Registry 元数据核对测试关系，不依赖产品中的业务专用逻辑。"""
    field = model._fields.get(name)
    if not field or field.type != field_type or field.comodel_name != comodel:
        raise ValueError(f"Registry relation mismatch: {model._name}.{name}")
    if inverse is not None and getattr(field, "inverse_name", None) != inverse:
        raise ValueError(f"Registry inverse mismatch: {model._name}.{name}")
    return field


def prepare_multi_root_tv(env):
    """生成两根 Collector 文件与不外发的逐记录 ORM Oracle 快照。"""
    ROOT.mkdir(parents=True, exist_ok=True)
    ROOT.chmod(0o700)
    if env.cr.dbname != "odoo18e_llm":
        raise RuntimeError("This TV is authorized only for the existing odoo18e_llm database")

    project = env["project.project"].search([("name", "=", "HOYMILES")], limit=2)
    if len(project) != 1:
        raise ValueError(f"Expected one exact HOYMILES main project, found {len(project)}")

    root_specs = [
        ("root_set_1", "world.depot.inbound.order", "inbound", "inbound_order_product_ids",
         "world.depot.inbound.order.product", "inbound_order_id"),
        ("root_set_2", "world.depot.outbound.order", "outbound", "outbound_order_product_ids",
         "world.depot.outbound.order.product", "outbound_order_id"),
    ]
    multi_roots = []
    oracle = {"database": env.cr.dbname, "project_name": project.name, "orders": []}
    evidence_roots = []

    for root_key, model_name, order_type, line_field, line_model_name, inverse_name in root_specs:
        model = env[model_name]
        line_model = env[line_model_name]
        order_lines = _registry_relation(
            model, line_field, "one2many", line_model_name, inverse_name
        )
        if order_type == "inbound":
            detail_field = "inbound_order_product_pallet_ids"
            detail_model_name = "world.depot.inbound.order.products.pallet"
            detail_inverse = "inbound_order_product_id"
            detail_model = env[detail_model_name]
            line_details = _registry_relation(
                line_model, detail_field, "one2many", detail_model_name, detail_inverse
            )
            detail_product = _registry_relation(
                detail_model, "product_id", "many2one", "product.product"
            )
        else:
            detail_field = None
            detail_model_name = None
            detail_inverse = None
            detail_model = None
            detail_product = _registry_relation(line_model, "product_id", "many2one", "product.product")
        for field_name in ("billno", "reference", "date", "project", "state", "type"):
            if field_name not in model._fields:
                raise ValueError(f"Required Registry field is missing: {model_name}.{field_name}")
        for field_name in (("pallets", "quantity") if order_type == "inbound" else ("quantity", "product_id")):
            if field_name not in line_model._fields:
                raise ValueError(f"Required Registry field is missing: {line_model_name}.{field_name}")
        if detail_model:
            for field_name in ("quantity", "product_id"):
                if field_name not in detail_model._fields:
                    raise ValueError(f"Required Registry field is missing: {detail_model_name}.{field_name}")

        type_choices = dict(model._fields["type"].selection)
        if order_type not in type_choices:
            raise ValueError(f"The expected order category is not present in {model_name}.type")

        domain = [
            ("project", "=", project.id),
            ("date", ">=", DATE_FROM),
            ("date", "<", DATE_UNTIL),
            ("state", "=", "confirm"),
            ("type", "=", order_type),
        ]
        source_query = {
            "model": model_name,
            "domain": [[name, operator, value] for name, operator, value in domain],
            "fields": ["billno", "reference", "date"],
            "order": "date asc",
        }
        collections = [{
            "key": "order_lines",
            "parent_key": "root",
            "relation_field": order_lines.name,
            "relation_model": line_model_name,
            "inverse_field": order_lines.inverse_name,
            "fields": ["pallets", "quantity"] if order_type == "inbound" else ["quantity", "product_id"],
            "order": "id asc",
        }]
        if order_type == "inbound":
            collections.extend([
                {
                    "key": "product_items",
                    "parent_key": "order_lines",
                    "relation_field": line_details.name,
                    "relation_model": detail_model_name,
                    "inverse_field": line_details.inverse_name,
                    "fields": ["quantity", "product_id"],
                    "order": "id asc",
                },
                {
                    "key": "products",
                    "parent_key": "product_items",
                    "relation_field": detail_product.name,
                    "relation_model": detail_product.comodel_name,
                    "inverse_field": None,
                    "fields": ["default_code", "name"],
                    "order": "id asc",
                },
            ])
        else:
            collections.append({
                "key": "products",
                "parent_key": "order_lines",
                "relation_field": detail_product.name,
                "relation_model": detail_product.comodel_name,
                "inverse_field": None,
                "fields": ["default_code", "name"],
                "order": "id asc",
            })
        tables = [
            {"name": "RootOrders", "source": "root", "columns": [
                {"label": "Order", "source_field": "billno"},
                {"label": "Reference", "source_field": "reference"},
                {"label": "Date", "source_field": "date"},
            ]},
            {"name": "OrderLines", "source": "order_lines", "columns": [
                {"label": "Order", "source_field": "parent.billno"},
                {"label": "Quantity", "source_field": "quantity"},
            ]},
        ]
        if order_type == "inbound":
            tables.extend([
                {"name": "ProductItems", "source": "product_items", "columns": [
                    {"label": "Quantity", "source_field": "quantity"},
                    {"label": "Pallet Multiplier", "source_field": "parent.pallets"},
                    {"label": "Product", "source_field": "product_id"},
                ]},
                {"name": "Products", "source": "products", "columns": [
                    {"label": "Code", "source_field": "default_code"},
                    {"label": "Name", "source_field": "name"},
                ]},
            ])
        else:
            tables.append({"name": "Products", "source": "products", "columns": [
                {"label": "Quantity", "source_field": "parent.quantity"},
                {"label": "Product Code", "source_field": "default_code"},
                {"label": "Product Name", "source_field": "name"},
            ]})
        collected = collect_export_dataset(
            env,
            source_query,
            collections,
            tables,
            "record_projection",
            page_size=100,
        )
        dataset = collected["dataset"]
        root_rows = model.search(domain, order="date asc, id asc")
        expected_orders, expected_lines = EXPECTED_COUNTS[model_name]
        if len(root_rows) != expected_orders or collected["root_count"] != expected_orders:
            raise ValueError(f"Unexpected source order count for {model_name}: {len(root_rows)}")
        if collected["relation_record_count"] < expected_lines:
            raise ValueError(f"Collector omitted detail records for {model_name}")

        # 独立 ORM Oracle 保存原始逐单与逐行值；业务聚合仅在 Provider 结果生成后计算。
        line_rows = line_model.search([(inverse_name, "in", root_rows.ids)], order=f"{inverse_name}, id")
        if len(line_rows) != expected_lines:
            raise ValueError(f"Unexpected independent ORM order-line count for {model_name}: {len(line_rows)}")
        product_values = {
            row["id"]: row for row in []
        }
        order_rows = {
            row["id"]: row
            for row in root_rows.read(["billno", "reference", "date"])
        }
        per_order_lines = {}
        if order_type == "inbound":
            line_values = {row["id"]: row for row in line_rows.read([inverse_name, "pallets", "quantity", detail_field])}
            detail_rows = detail_model.search(
                [(detail_inverse, "in", line_rows.ids)], order=f"{detail_inverse}, id"
            )
            if len(detail_rows) != expected_lines:
                raise ValueError(f"Unexpected independent product-item count: {len(detail_rows)}")
            detail_values = {row["id"]: row for row in detail_rows.read([detail_inverse, "quantity", "product_id"])}
            product_ids = sorted({
                product_id for row in detail_values.values()
                if (product_id := _many2one_id(row["product_id"])) is not None
            })
            product_values = {row["id"]: row for row in env["product.product"].browse(product_ids).read(["default_code", "name"])}
            per_line_details = {}
            for detail_id, detail in detail_values.items():
                line_id = _many2one_id(detail[detail_inverse])
                product_id = _many2one_id(detail["product_id"])
                product = product_values.get(product_id, {})
                per_line_details.setdefault(line_id, []).append({
                    "id": detail_id,
                    "quantity_per_pallet": detail["quantity"],
                    "product_id": product_id,
                    "product_code": product.get("default_code") or "",
                    "product_name": product.get("name") or "",
                })
            for line_id, line in line_values.items():
                order_id = _many2one_id(line[inverse_name])
                per_order_lines.setdefault(order_id, []).append({
                    "id": line_id,
                    "pallet_count": line["pallets"],
                    "computed_product_quantity": line["quantity"],
                    "product_items": per_line_details.get(line_id, []),
                })
        else:
            line_values = {row["id"]: row for row in line_rows.read([inverse_name, "quantity", "product_id"])}
            product_ids = sorted({
                product_id for row in line_values.values()
                if (product_id := _many2one_id(row["product_id"])) is not None
            })
            product_values = {row["id"]: row for row in env["product.product"].browse(product_ids).read(["default_code", "name"])}
            for line_id, line in line_values.items():
                order_id = _many2one_id(line[inverse_name])
                product_id = _many2one_id(line["product_id"])
                product = product_values.get(product_id, {})
                per_order_lines.setdefault(order_id, []).append({
                    "id": line_id,
                    "quantity": line["quantity"],
                    "product_id": product_id,
                    "product_code": product.get("default_code") or "",
                    "product_name": product.get("name") or "",
                })
        for order_id, order in order_rows.items():
            oracle["orders"].append({
                "direction": order_type,
                "id": order_id,
                "billno": order.get("billno") or "",
                "reference": order.get("reference") or "",
                "date": str(order.get("date") or ""),
                "lines": per_order_lines.get(order_id, []),
            })

        # Collector 生成的 root 与显式关系节点不作业务变换，只包入通用多根数组。
        multi_roots.append({
            "key": root_key,
            "root": dataset["root"],
            "relations": dataset["relations"],
        })
        evidence_roots.append({
            "key": root_key,
            "model": model_name,
            "selected_type": order_type,
            "domain": source_query["domain"],
            "root_count": collected["root_count"],
            "root_page_count": collected["root_page_count"],
            "relation_record_count": collected["relation_record_count"],
            "relation_pair_count": collected["relation_pair_count"],
            "collector_payload_bytes": collected["payload_bytes"],
            "collector_handoff_sha256": collected["handoff_sha256"],
            "root_identity_sha256": collected["root_identity_sha256"],
            "relation_digests": collected["relation_digests"],
        })

    envelope = {
        "schema_version": "office.export.multi_root_dataset.tv.v1",
        "roots": multi_roots,
    }
    dataset_bytes = _write_json(ROOT / "dataset.json", envelope)
    _write_json(ROOT / "oracle_raw_source.json", oracle)
    summary = {
        "database": env.cr.dbname,
        "uid": env.uid,
        "project_name": project.name,
        "date_from_inclusive": DATE_FROM,
        "date_until_exclusive": DATE_UNTIL,
        "state_value": "confirm",
        "source_root_count": len(multi_roots),
        "dataset_bytes": len(dataset_bytes),
        "dataset_sha256": _sha256(dataset_bytes),
        "oracle_order_count": len(oracle["orders"]),
        "oracle_line_count": sum(len(order["lines"]) for order in oracle["orders"]),
        "collector_roots": evidence_roots,
        "raw_oracle_business_aggregates_precomputed": False,
        "dataset_only_file_upload": True,
    }
    _write_json(ROOT / "prepared_inputs_summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


prepare_multi_root_tv(env)
