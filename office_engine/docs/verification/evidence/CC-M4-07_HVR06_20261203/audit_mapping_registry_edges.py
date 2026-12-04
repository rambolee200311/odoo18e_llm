"""比较预制 Mapping 中关键关系与本次只读 Odoo Registry 快照。"""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent
REGISTRY = json.loads((EVIDENCE / "ATR-RUN-002_registry_mapping_edges.log").read_text(encoding="utf-8"))
PROMPTS = ROOT / "office_engine_m3" / "prompts" / "business_semantic_mapping"

EXPECTED = [
    ("world.depot.inbound.order", "inbound_order_product_ids", "one2many", "world.depot.inbound.order.product"),
    ("world.depot.inbound.order.product", "inbound_order_id", "many2one", "world.depot.inbound.order"),
    ("world.depot.inbound.order.product", "inbound_order_product_pallet_ids", "one2many", "world.depot.inbound.order.products.pallet"),
    ("world.depot.inbound.order.products.pallet", "inbound_order_product_id", "many2one", "world.depot.inbound.order.product"),
    ("world.depot.inbound.order.products.pallet", "inbound_order_id", "many2one", "world.depot.inbound.order"),
    ("world.depot.inbound.order.product", "product_serial_number_ids", "one2many", "world.depot.inbound.order.product.serial.number"),
    ("world.depot.outbound.order", "outbound_order_product_ids", "one2many", "world.depot.outbound.order.product"),
    ("world.depot.outbound.order", "outbound_order_pack_ids", "one2many", "world.depot.outbound.order.pack.info"),
    ("world.depot.outbound.order.pack.info", "pack_product_ids", "one2many", "world.depot.outbound.order.pack.product"),
    ("world.depot.outbound.order.pack.product", "product_id", "many2one", "product.product"),
    ("project.project", "category", "many2one", "product.category"),
    ("project.project", "owner", "many2one", "res.partner"),
    ("project.project", "warehouse", "many2one", "stock.warehouse"),
    ("project.project", "inbound_pick_type", "many2one", "stock.picking.type"),
    ("project.project", "outbound_pick_type", "many2one", "stock.picking.type"),
    ("res.partner", "parent_id", "many2one", "res.partner"),
    ("res.partner", "child_ids", "one2many", "res.partner"),
    ("res.partner", "category_id", "many2many", "res.partner.category"),
    ("stock.quant", "product_id", "many2one", "product.product"),
    ("stock.quant", "location_id", "many2one", "stock.location"),
    ("stock.move.line", "product_uom_id", "many2one", "uom.uom"),
    ("stock.picking", "inbound_order_id", "many2one", "world.depot.inbound.order"),
    ("stock.picking", "outbound_order_id", "many2one", "world.depot.outbound.order"),
    ("stock.quant.package", "inbound_order_id", "many2one", "world.depot.inbound.order"),
]

checks = []
for model_name, field_name, field_type, relation in EXPECTED:
    model = REGISTRY["models"].get(model_name, {})
    field = model.get("fields", {}).get(field_name, {})
    passed = model.get("present") and field.get("type") == field_type and field.get("relation") == relation
    checks.append((model_name, field_name, passed, field.get("type"), field.get("relation")))
    if not passed:
        raise AssertionError(f"Registry mismatch: {model_name}.{field_name}: {field}")

package_lot = REGISTRY["models"]["world.depot.outbound.order.pack.product"]["fields"]["lot_id"]
assert package_lot["type"] == "many2one" and package_lot["relation"] == "_unknown"
assert REGISTRY["models"]["stock.production.lot"]["present"] is False

mapping_files = sorted(PROMPTS.glob("*.md"))
assert len(mapping_files) == 5
prompt_text = {path.stem: path.read_text(encoding="utf-8") for path in mapping_files}
assert "quantity × 父行.pallets" in prompt_text["inbound_order"]
assert "并未乘 `count`" in prompt_text["outbound_order"]
assert "source_project_id" in prompt_text["contact"]

print(f"Database: {REGISTRY['database']}")
print(f"Registry edges verified: {len(checks)}/{len(checks)}")
print("Confirmed Registry caveat: pack-product.lot_id -> _unknown; stock.production.lot model absent")
print("Prompt assets checked: " + ", ".join(path.name for path in mapping_files))
for model_name, field_name, _passed, field_type, relation in checks:
    print(f"PASS {model_name}.{field_name}: {field_type} -> {relation}")
