"""Remove only the M4 TV synthetic fixture recorded by prepare_fixture.py."""

import json
from pathlib import Path


DB_NAME = "odoo18e_llm"
MARKER = "M4TV-20261117-7F2A"
MANIFEST_PATH = Path("office_engine/docs/verification/M4_TV/evidence/fixture_manifest.json")

if env.cr.dbname != DB_NAME:
    raise RuntimeError(f"Refusing to write to unexpected database: {env.cr.dbname}")
manifest = json.loads(MANIFEST_PATH.read_text())
if manifest.get("database") != DB_NAME or manifest.get("marker") != MARKER:
    raise RuntimeError("Fixture manifest does not match this database and marker")

ids = manifest["cleanup_ids"]
orders = env["world.depot.outbound.order"].browse(ids["orders"]).exists()
if any(not order.project.name.startswith(MARKER) for order in orders):
    raise RuntimeError("Refusing to delete an order outside the synthetic marker")

lines = env["world.depot.outbound.order.product"].search([("outbound_order_id", "in", orders.ids)])
lines.unlink()
orders.unlink()
env["product.template"].browse(ids["product_templates"]).exists().unlink()
env["project.project"].browse(ids["projects"]).exists().unlink()
env["res.partner"].browse(ids["partners"]).exists().unlink()
env["product.category"].browse(ids["product_category"]).exists().unlink()
env.cr.commit()

left = {
    "orders": env["world.depot.outbound.order"].search_count([("project.name", "ilike", MARKER)]),
    "projects": env["project.project"].search_count([("name", "ilike", MARKER)]),
    "products": env["product.template"].search_count([("name", "ilike", MARKER)]),
    "partners": env["res.partner"].search_count([("name", "ilike", MARKER)]),
    "categories": env["product.category"].search_count([("name", "ilike", MARKER)]),
}
print("M4TV_FIXTURE_CLEANUP", json.dumps(left, sort_keys=True))
if any(left.values()):
    raise RuntimeError("Fixture cleanup left marked data behind")
