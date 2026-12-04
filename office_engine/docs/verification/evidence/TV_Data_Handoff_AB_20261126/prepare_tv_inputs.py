"""为数据交付结构 A/B TV 准备只读 ORM 数据、两种 JSON 和独立 Oracle。

本脚本由现有 Odoo shell 执行；只读取 `odoo18e_llm`，不创建或修改业务记录。
现有格式通过产品 Collector/Handoff 函数生成；嵌套格式按 Registry 关系元数据组装。
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from openpyxl import load_workbook

from odoo.addons.office_engine_m3.services.dataset_collector import collect_export_dataset
from odoo.addons.office_engine_m3.services.data_handoff import build_provider_instruction


ROOT = Path("office_engine/docs/verification/evidence/TV_Data_Handoff_AB_20261126")
HVR = Path("office_engine/docs/implementation/evidence/CC-M4-05/HVR05")
SOURCE_XLSX = HVR / "HVR05_12_round2_v1187_download.xlsx"
PRIOR_ORACLE = HVR / "HVR05_15_round3_oracle.json"
PRIOR_DETAIL_ORACLE = HVR / "HVR05_35_round3_detail_line_oracle.json"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _sha256(content: bytes) -> str:
    """返回字节内容的 SHA-256。"""
    return hashlib.sha256(content).hexdigest()


def _write_json(path: Path, value) -> bytes:
    """以稳定紧凑格式写入 JSON，并返回写入的 UTF-8 字节。"""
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
    """从 Odoo read() 的 Many2one 值中取出 ID；空值保持为空。"""
    if value in (False, None):
        return None
    if isinstance(value, (list, tuple)) and value and type(value[0]) is int:
        return value[0]
    raise ValueError("ORM returned an unexpected Many2one representation")


def _many2one_display(value):
    """返回 Odoo read() 的 Many2one 显示值，不将展示文字当作关系键。"""
    if value in (False, None):
        return None
    if isinstance(value, (list, tuple)) and len(value) > 1 and isinstance(value[1], str):
        return value[1]
    raise ValueError("ORM returned an unexpected Many2one display value")


def _check_relation(owner_model, field_name, field_type, comodel_name, inverse_name=None):
    """按当前 Registry 验证 A/B 数据组装所用关系类型及目标模型。"""
    relation = owner_model._fields.get(field_name)
    if not relation:
        raise ValueError(f"Registry relation is missing: {owner_model._name}.{field_name}")
    if relation.type != field_type or relation.comodel_name != comodel_name:
        raise ValueError(f"Registry relation differs from TV mapping: {owner_model._name}.{field_name}")
    if inverse_name and getattr(relation, "inverse_name", None) != inverse_name:
        raise ValueError(f"Registry inverse differs from TV mapping: {owner_model._name}.{field_name}")
    return relation


def prepare_tv_inputs(env):
    """生成同源 A/B 载荷、225 单据 Oracle 与输入摘要，所有读取均经 ORM。"""
    ROOT.mkdir(parents=True, exist_ok=True)
    source_bytes = SOURCE_XLSX.read_bytes()
    source_sha = _sha256(source_bytes)
    shutil.copyfile(SOURCE_XLSX, ROOT / "input_v2.xlsx")
    (ROOT / "input_v2.xlsx").chmod(0o600)

    workbook = load_workbook(SOURCE_XLSX, data_only=True, read_only=True)
    sheet = workbook["入库订单"]
    header = next(sheet.iter_rows(min_row=1, max_row=1, values_only=True))
    header_index = {name: index for index, name in enumerate(header)}
    required_headers = {"订单编号", "Ref", "__office_record_id"}
    if not required_headers.issubset(header_index):
        raise ValueError("The v2 workbook is missing required identity headers")
    workbook_rows = []
    for row in sheet.iter_rows(min_row=2, values_only=True):
        if not any(value is not None for value in row):
            continue
        workbook_rows.append({
            "order_id": int(row[header_index["__office_record_id"]]),
            "order_number": row[header_index["订单编号"]],
            "reference": row[header_index["Ref"]],
            "values": list(row),
        })
    workbook.close()
    order_ids = [row["order_id"] for row in workbook_rows]
    if len(workbook_rows) != 225 or len(order_ids) != len(set(order_ids)):
        raise ValueError("The v2 workbook did not contain 225 unique order identities")

    order_model = env["world.depot.inbound.order"]
    picking_model = env["stock.picking"]
    move_line_model = env["stock.move.line"]
    location_model = env["stock.location"]
    order_pick_relation = _check_relation(
        order_model, "stock_picking_id", "many2one", "stock.picking"
    )
    picking_order_relation = _check_relation(
        picking_model, "inbound_order_id", "many2one", "world.depot.inbound.order"
    )
    picking_lines_relation = _check_relation(
        picking_model, "move_line_ids", "one2many", "stock.move.line", "picking_id"
    )
    line_picking_relation = _check_relation(
        move_line_model, "picking_id", "many2one", "stock.picking"
    )
    line_location_relation = _check_relation(
        move_line_model, "location_dest_id", "many2one", "stock.location"
    )

    orders = order_model.browse(order_ids).exists()
    if set(orders.ids) != set(order_ids):
        raise ValueError("The workbook contains order identities missing from the ORM")
    order_values = {
        row["id"]: row
        for row in orders.read(["billno", "reference", "stock_picking_id"])
    }
    order_to_picking = {
        order_id: _many2one_id(order_values[order_id]["stock_picking_id"])
        for order_id in order_ids
    }
    picking_ids = sorted({value for value in order_to_picking.values() if value})
    if len(picking_ids) != 224:
        raise ValueError(f"Expected 224 pickings from v2 order links, found {len(picking_ids)}")

    # A：调用当前 Collector 与 Handoff builder，保持 root/relations/pairs 格式。
    current_collected = collect_export_dataset(
        env,
        {
            "model": picking_model._name,
            "domain": [
                ["id", "in", picking_ids],
            ],
            "fields": ["inbound_order_id"],
            "order": "id asc",
        },
        [{
            "key": "move_lines",
            "relation_field": picking_lines_relation.name,
            "relation_model": picking_lines_relation.comodel_name,
            "inverse_field": picking_lines_relation.inverse_name,
            "fields": ["location_dest_id"],
            "order": "id asc",
        }],
        [
            {"name": "Pickings", "source": "root", "columns": [
                {"label": "Inbound Order", "source_field": "inbound_order_id"},
            ]},
            {"name": "MoveLines", "source": "move_lines", "columns": [
                {"label": "Target Location", "source_field": "location_dest_id"},
            ]},
        ],
        "record_projection",
        page_size=100,
    )
    current_handoff = build_provider_instruction(
        "Independent A/B TV carrier; the common task is sent separately.",
        current_collected,
        input_sha256=source_sha,
    )
    a_bytes = current_handoff.data_file.content
    (ROOT / "dataset_A_current_collector.json").write_bytes(a_bytes)
    (ROOT / "dataset_A_current_collector.json").chmod(0o600)
    a_envelope = json.loads(a_bytes.decode("utf-8"))
    a_dataset = a_envelope["dataset"]

    # 读取一次 ORM 快照，供嵌套装配及独立 Oracle 使用。
    picking_rows = {
        row["id"]: row
        for row in picking_model.browse(picking_ids).read(["inbound_order_id", "move_line_ids"])
    }
    actual_order_by_picking = {
        picking_id: _many2one_id(row["inbound_order_id"])
        for picking_id, row in picking_rows.items()
    }
    if actual_order_by_picking != {
        picking_id: order_id for order_id, picking_id in order_to_picking.items() if picking_id
    }:
        raise ValueError("Order and picking ORM relations are not reciprocal")

    move_lines = move_line_model.search(
        [("picking_id", "in", picking_ids)], order="picking_id, id"
    )
    move_line_rows = move_lines.read(["picking_id", "location_dest_id"])
    if len(move_line_rows) != 4547:
        raise ValueError(f"Expected 4547 related details from the ORM, found {len(move_line_rows)}")
    location_ids = sorted({
        loc_id for row in move_line_rows
        if (loc_id := _many2one_id(row["location_dest_id"])) is not None
    })
    location_values = {
        row["id"]: row["complete_name"]
        for row in location_model.browse(location_ids).read(["complete_name"])
    }

    detail_rows_by_picking = {}
    oracle_details = []
    expected_records = []
    workbook_order_by_id = {row["order_id"]: row for row in workbook_rows}
    for row in move_line_rows:
        picking_id = _many2one_id(row["picking_id"])
        order_id = actual_order_by_picking.get(picking_id)
        if not order_id:
            raise ValueError(f"Move line {row['id']} does not resolve to a source order")
        location_id = _many2one_id(row["location_dest_id"])
        location_name = location_values.get(location_id) if location_id else None
        nested_line = {
            "record_id": row["id"],
            "fields": {
                "location_dest_id": {
                    "record_id": location_id,
                    "complete_name": location_name,
                } if location_id else None,
            },
        }
        detail_rows_by_picking.setdefault(picking_id, []).append(nested_line)
        workbook_order = workbook_order_by_id[order_id]
        oracle_details.append({
            "order_id": order_id,
            "picking_id": picking_id,
            "detail_id": row["id"],
            "order_number": workbook_order["order_number"],
            "reference": workbook_order["reference"],
            "target_location_id": location_id,
            "target_location": location_name,
        })
        expected_records.append((order_id, row["id"], location_id, location_name))

    # B：依据相同的 Registry 关系，由根订单递归组装嵌套关系 JSON。
    nested_roots = []
    for order_id in order_ids:
        picking_id = order_to_picking[order_id]
        picking_node = None
        if picking_id:
            picking_node = {
                "record_id": picking_id,
                "relations": {
                    "move_line_ids": detail_rows_by_picking.get(picking_id, []),
                },
            }
        nested_roots.append({
            "record_id": order_id,
            "relations": {"stock_picking_id": picking_node},
        })

    nested_dataset = {
        "schema_version": "office.export.nested.dataset.tv.v1",
        "root": {
            "model": order_model._name,
            "record_count": len(nested_roots),
            "records": nested_roots,
        },
        "relation_schema": [
            {
                "owner_model": order_model._name,
                "field": order_pick_relation.name,
                "type": order_pick_relation.type,
                "comodel": order_pick_relation.comodel_name,
            },
            {
                "owner_model": picking_model._name,
                "field": picking_lines_relation.name,
                "type": picking_lines_relation.type,
                "comodel": picking_lines_relation.comodel_name,
                "inverse": picking_lines_relation.inverse_name,
            },
            {
                "owner_model": move_line_model._name,
                "field": line_location_relation.name,
                "type": line_location_relation.type,
                "comodel": line_location_relation.comodel_name,
                "value_field": "complete_name",
            },
        ],
    }
    b_envelope = {
        "schema_version": "office.export.nested.handoff.tv.v1",
        "carrier_sha256": source_sha,
        "dataset": nested_dataset,
    }
    b_bytes = json.dumps(
        b_envelope,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    (ROOT / "dataset_B_nested.json").write_bytes(b_bytes)
    (ROOT / "dataset_B_nested.json").chmod(0o600)

    # 对两种载荷做相同 ORM Oracle 的关系三元组对比，确认 A/B 仅结构有别。
    a_roots = {row["id"]: row for row in a_dataset["root"]["records"]}
    a_child = {row["id"]: row for row in a_dataset["relations"]["move_lines"]["records"]}
    a_pairs = a_dataset["relations"]["move_lines"]["pairs"]
    a_records = set()
    for picking_id, detail_id in a_pairs:
        root = a_roots[picking_id]
        order_id = _many2one_id(root.get("inbound_order_id"))
        location_value = a_child[detail_id].get("location_dest_id")
        location_id = _many2one_id(location_value)
        location_name = _many2one_display(location_value) if location_id else None
        a_records.add((order_id, detail_id, location_id, location_name))
    b_records = set()
    for order_node in nested_roots:
        order_id = order_node["record_id"]
        pick_node = order_node["relations"]["stock_picking_id"]
        if not pick_node:
            continue
        for line_node in pick_node["relations"]["move_line_ids"]:
            location_node = line_node["fields"]["location_dest_id"]
            b_records.add((
                order_id,
                line_node["record_id"],
                location_node["record_id"] if location_node else None,
                location_node["complete_name"] if location_node else None,
            ))
    if a_records != b_records or b_records != set(expected_records):
        raise ValueError("A/B relation content does not match the independent ORM dataset")

    # 复核历史范围 Oracle，避免本次使用的数据集偏离已验收的 v2 范围。
    prior = json.loads(PRIOR_ORACLE.read_text(encoding="utf-8"))
    prior_detail = json.loads(PRIOR_DETAIL_ORACLE.read_text(encoding="utf-8"))
    if (prior["order_count"], prior["picking_count"], prior["detail_line_count"]) != (225, 224, 4547):
        raise ValueError("The previous HVR Oracle counts do not match the authorized TV scope")
    if prior_detail["detail_line_count"] != 4547:
        raise ValueError("The prior detail-line Oracle count differs from the TV scope")

    oracle = {
        "source_workbook": SOURCE_XLSX.name,
        "source_workbook_sha256": source_sha,
        "scope": {
            "order_count": len(order_ids),
            "picking_count": len(picking_ids),
            "detail_line_count": len(move_line_rows),
        },
        "expected_detail_rows": sorted(
            oracle_details, key=lambda row: (row["order_id"], row["detail_id"])
        ),
        "independent_source": "Odoo ORM read in odoo18e_llm; order->picking->move_line->location Registry relations.",
        "prior_hvr_oracle_crosscheck": {
            "order_count": prior["order_count"],
            "picking_count": prior["picking_count"],
            "detail_line_count": prior["detail_line_count"],
            "detail_location_oracle_rows": prior_detail["detail_line_count"],
        },
    }
    _write_json(ROOT / "oracle_expected.json", oracle)

    summary = {
        "source_workbook": str(SOURCE_XLSX),
        "source_workbook_sha256": source_sha,
        "source_workbook_bytes": len(source_bytes),
        "order_count": len(order_ids),
        "picking_count": len(picking_ids),
        "detail_line_count": len(move_line_rows),
        "a_current_collector": {
            "schema_version": a_dataset["schema_version"],
            "root_model": a_dataset["root"]["model"],
            "root_records": a_dataset["root"]["record_count"],
            "relation_model": a_dataset["relations"]["move_lines"]["model"],
            "relation_records": a_dataset["relations"]["move_lines"]["record_count"],
            "relation_pairs": a_dataset["relations"]["move_lines"]["pair_count"],
            "payload_bytes": len(current_collected["payload"]),
            "provider_dataset_file_bytes": len(a_bytes),
            "provider_dataset_file_sha256": _sha256(a_bytes),
            "provider_projection_root_rows": len(a_envelope["provider_projection"]["root_rows"]),
            "provider_projection_detail_rows": len(a_envelope["provider_projection"]["collections"]["move_lines"]),
        },
        "b_root_centered_nested": {
            "schema_version": nested_dataset["schema_version"],
            "root_model": nested_dataset["root"]["model"],
            "root_records": len(nested_roots),
            "picking_records": len(picking_ids),
            "detail_records": len(move_line_rows),
            "provider_dataset_file_bytes": len(b_bytes),
            "provider_dataset_file_sha256": _sha256(b_bytes),
        },
        "same_relation_content_oracle_check": {
            "a_record_count": len(a_records),
            "b_record_count": len(b_records),
            "orm_record_count": len(expected_records),
            "identical": a_records == b_records == set(expected_records),
        },
    }
    _write_json(ROOT / "prepared_inputs_summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


prepare_tv_inputs(env)
