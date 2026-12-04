"""用隐藏 Oracle 检查 CC-M4-06 Provider 测试交付的嵌套数据集。"""

import argparse
import hashlib
import json
import os
from collections import defaultdict
from pathlib import Path


def _all_edge_records(root, edge):
    """按声明的 parent_key 从嵌套根记录收集某一关系边的全部记录。"""
    if edge.get("parent_key") == "root":
        parents = (root.get("root") or {}).get("records", [])
    else:
        parents, _ = _all_edge_records(
            root,
            next(item for item in root.get("relations", []) if item.get("key") == edge["parent_key"]),
        )
    related = []
    pair_count = 0
    for parent in parents:
        value = (parent.get("relations") or {}).get(edge.get("key"))
        if value is None:
            continue
        children = value if isinstance(value, list) else [value]
        related.extend(children)
        pair_count += len(children)
    return related, pair_count


def _edge_records(root, relation_model):
    """返回特定目标模型对应的边及其实际嵌套记录。"""
    found = []
    for edge in root.get("relations", []):
        if edge.get("relation_model") == relation_model:
            records, pairs = _all_edge_records(root, edge)
            found.append((edge, records, pairs))
    return found


def _verify_run(run_index, root_dir, oracle):
    """核对根记录、关系配对、源字段和关系粒度。"""
    dataset_path = root_dir / f"RUN-{run_index:02d}_dataset.json"
    dataset_bytes = dataset_path.read_bytes()
    dataset = json.loads(dataset_bytes)
    roots = dataset.get("roots", [])
    errors = []
    sales = [item for item in roots if (item.get("root") or {}).get("model") == "sale.order"]
    offices = [item for item in roots if (item.get("root") or {}).get("model") == "res.partner"]
    if len(roots) != 2 or len(sales) != 1 or len(offices) != 1:
        errors.append("expected two independent roots: sales orders and office contacts")

    actual_group_totals = defaultdict(float)
    order_line_ids = []
    product_ids = []
    if len(sales) == 1:
        sales_root = sales[0]
        order_ids = sorted(record["id"] for record in (sales_root.get("root") or {}).get("records", []))
        if order_ids != sorted(oracle["fixture_ids_by_model"]["sale.order"]):
            errors.append("sales root record identities differ from the synthetic fixture Oracle")
        line_edges = _edge_records(sales_root, "sale.order.line")
        product_edges = _edge_records(sales_root, "product.product")
        if len(line_edges) != 1 or len(product_edges) != 1:
            errors.append("the sales source must contain order-line and product relation edges")
        elif len(line_edges) == len(product_edges) == 1:
            line_edge, lines, line_pairs = line_edges[0]
            product_edge, products, product_pairs = product_edges[0]
            order_line_ids = sorted(line["id"] for line in lines)
            unique_products = {product["id"]: product for product in products}
            product_ids = sorted(unique_products)
            if order_line_ids != sorted(oracle["fixture_ids_by_model"]["sale.order.line"]):
                errors.append("order-line identities differ from the synthetic fixture Oracle")
            if product_ids != sorted(oracle["fixture_ids_by_model"]["product.product"]):
                errors.append("product identities differ from the synthetic fixture Oracle")
            if line_edge.get("record_count") != len(lines) or line_edge.get("pair_count") != line_pairs:
                errors.append("order-line receipt counts differ from nested handoff contents")
            if product_edge.get("record_count") != len(unique_products) or product_edge.get("pair_count") != product_pairs:
                errors.append("product receipt counts differ from nested handoff contents")
            for order in (sales_root.get("root") or {}).get("records", []):
                customer_value = (order.get("fields") or {}).get("partner_id")
                if not customer_value:
                    errors.append(f"order {order.get('id')} lacks the customer value needed by the Oracle")
                    continue
                for line in ((order.get("relations") or {}).get(line_edge.get("key")) or []):
                    fields = line.get("fields") or {}
                    order_ref = fields.get("order_id")
                    product_value = fields.get("product_id")
                    product_record = ((line.get("relations") or {}).get(product_edge.get("key")) or {})
                    product_fields = product_record.get("fields") or {}
                    product_id = product_record.get("id")
                    code = product_fields.get("default_code") or product_fields.get("code")
                    name = product_fields.get("name")
                    quantity = fields.get("product_uom_qty")
                    if not order_ref or not product_value or not code or not name or quantity is None:
                        errors.append(f"line {line.get('id')} lacks an input required by the independent grouping Oracle")
                        continue
                    if order_ref[0] != order.get("id") or product_value[0] != product_id or product_id not in unique_products:
                        errors.append(f"line {line.get('id')} relation IDs do not match its nested order/product records")
                    key = (customer_value[1], code, name)
                    actual_group_totals[key] += quantity
            actual_groups = sorted([*key, int(value) if float(value).is_integer() else value] for key, value in actual_group_totals.items())
            if actual_groups != sorted(oracle["expected_groups"]):
                errors.append("nested line/product values do not independently reproduce the expected grouped result")

    office_names = []
    actual_offices = []
    office_edge_counts = {}
    if len(offices) == 1:
        office_root = offices[0]
        office_records = (office_root.get("root") or {}).get("records", [])
        office_names = sorted((record.get("fields") or {}).get("name", "") for record in office_records)
        expected_office_names = sorted(row[0] for row in oracle["expected_offices"])
        if office_names != expected_office_names:
            errors.append("office root record set differs from the synthetic fixture Oracle")
        tag_edges = _edge_records(office_root, "res.partner.category")
        if len(tag_edges) != 1:
            errors.append("office contacts do not declare exactly one tag relation edge")
        else:
            tag_edge, tag_records, tag_pairs = tag_edges[0]
            unique_tags = {record["id"]: record for record in tag_records}
            expected_tag_ids = sorted(oracle["fixture_ids_by_model"]["res.partner.category"])
            if sorted(unique_tags) != expected_tag_ids:
                errors.append("category-tag identities differ from the synthetic fixture Oracle")
            if tag_edge.get("record_count") != len(unique_tags) or tag_edge.get("pair_count") != tag_pairs:
                errors.append("tag receipt counts differ from nested handoff contents")
            for record in office_records:
                tag_values = ((record.get("relations") or {}).get(tag_edge.get("key"))) or []
                tags = sorted((item.get("fields") or {}).get("name", "") for item in tag_values)
                fields = record.get("fields") or {}
                actual_offices.append((fields.get("name", ""), fields.get("city", ""), "、".join(tags)))
            if sorted(actual_offices) != sorted(tuple(row) for row in oracle["expected_offices"]):
                errors.append("office/tag nested values differ from the synthetic fixture Oracle")
            office_edge_counts[tag_edge.get("key")] = {"records": len(unique_tags), "pairs": tag_pairs}

    return {
        "run_index": run_index,
        "dataset_file": dataset_path.name,
        "dataset_sha256": hashlib.sha256(dataset_bytes).hexdigest(),
        "roots": [
            {
                "key": item.get("key"),
                "model": (item.get("root") or {}).get("model"),
                "record_count": (item.get("root") or {}).get("record_count"),
                "relation_counts": [
                    {
                        "key": edge.get("key"),
                        "model": edge.get("relation_model"),
                        "records": edge.get("record_count"),
                        "pairs": edge.get("pair_count"),
                    }
                    for edge in item.get("relations", [])
                ],
            }
            for item in roots
        ],
        "sales_order_ids": sorted(
            record["id"] for record in (sales[0].get("root") or {}).get("records", [])
        ) if len(sales) == 1 else [],
        "order_line_ids": order_line_ids,
        "product_ids": product_ids,
        "office_names": office_names,
        "office_tag_edges": office_edge_counts,
        "errors": errors,
        "pass": not errors,
    }


def main():
    """在 Provider 测试结束后，用隐藏 Oracle 离线审查 handoff 数据。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--runs", type=int, nargs="+", required=True)
    args = parser.parse_args()
    oracle = json.loads((args.evidence_dir / "hidden_oracle.json").read_text(encoding="utf-8"))
    results = [_verify_run(index, args.evidence_dir, oracle) for index in args.runs]
    result = {"oracle_was_not_sent_to_provider": True, "results": results}
    output_path = args.evidence_dir / "handoff_oracle.json"
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(output_path, 0o600)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
