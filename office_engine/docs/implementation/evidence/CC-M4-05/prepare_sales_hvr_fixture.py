"""为 CC-M4-05 准备隔离的合成销售报价及独立 Oracle。"""

import hashlib
import json
from datetime import date, datetime, time, timedelta
from pathlib import Path
from uuid import uuid4

from odoo import Command


EXPECTED_DB = "odoo18e_llm"
TEST_USER_ID = 629
EVIDENCE_DIR = Path("office_engine/docs/implementation/evidence/CC-M4-05")
ORACLE_PATH = EVIDENCE_DIR / "sales_hvr_oracle.json"


def _build_line_commands(products, product_prices, order_index):
    """生成单据行命令；返回与真实 ORM 字段一致的创建命令列表。"""
    commands = []
    line_count = 1 + (order_index % 3)
    quantities = []
    for line_index in range(line_count):
        product = products[(order_index + line_index) % len(products)]
        quantity = float(1 + ((order_index + 2 * line_index) % 9))
        unit_price = product_prices[product.id]
        commands.append(
            Command.create(
                {
                    "product_id": product.id,
                    "product_uom": product.uom_id.id,
                    "product_uom_qty": quantity,
                    "price_unit": unit_price,
                    "discount": 0.0,
                    "tax_id": [Command.clear()],
                }
            )
        )
        quantities.append({"product_id": product.id, "quantity": quantity, "unit_price": unit_price})
    return commands, quantities


def prepare_fixture(env):
    """创建合成客户、产品、报价及 Oracle；仅使用 `odoo18e_llm`。"""
    if env.cr.dbname != EXPECTED_DB:
        raise RuntimeError(f"Refusing fixture setup on unexpected database: {env.cr.dbname}")
    if ORACLE_PATH.exists():
        raise FileExistsError(f"Refusing duplicate fixture setup: {ORACLE_PATH}")

    user = env["res.users"].browse(TEST_USER_ID).exists()
    if not user or user.login != "m4.hvr.tester" or not user.has_group("sales_team.group_sale_salesman"):
        raise RuntimeError("The authorized non-admin HVR user is missing or has unexpected groups.")
    if user.has_group("base.group_system") or user.has_group("llm.group_llm_manager"):
        raise RuntimeError("Refusing to seed data for a privileged HVR user.")

    company = user.company_id
    if not company or company not in user.company_ids:
        raise RuntimeError("The HVR user has no valid company context.")
    marker = uuid4().hex[:8].upper()
    label = f"M4 HVR {marker}"
    base_date = date(2026, 11, 1)
    expected_orders = []
    expected_lines = []

    with env.cr.savepoint():
        # 开发库没有价目表时，仅创建本夹具专用的价目表，不改公司默认配置。
        pricelist = env["product.pricelist"].create(
            {
                "name": f"{label} Fixture Pricelist",
                "currency_id": company.currency_id.id,
                "company_id": company.id,
            }
        )
        partners = env["res.partner"].create(
            [
                {
                    "name": f"{label} Customer {letter}",
                    "company_type": "company",
                    "customer_rank": 1,
                    "company_id": company.id,
                }
                for letter in ("Red", "Blue", "Green")
            ]
        )
        templates = env["product.template"].create(
            [
                {
                    "name": f"{label} {product_name}",
                    "type": "consu",
                    "categ_id": env.ref("product.product_category_all").id,
                    "uom_id": env.ref("uom.product_uom_unit").id,
                    "uom_po_id": env.ref("uom.product_uom_unit").id,
                    "default_code": f"M4HVR-{marker}-{index + 1:02d}",
                    "list_price": [12.5, 18.75, 27.0, 39.5][index],
                    "sale_ok": True,
                    "purchase_ok": False,
                    "company_id": company.id,
                }
                for index, product_name in enumerate(("Panel", "Bracket", "Seal", "Wrap"))
            ]
        )
        products = templates.mapped("product_variant_id")
        product_prices = {product.id: [12.5, 18.75, 27.0, 39.5][index] for index, product in enumerate(products)}

        sale_model = env["sale.order"].with_user(user).with_company(company)
        vals_list = []
        order_blueprints = []

        def add_order(order_index, partner_index, order_date, in_target_window, sent=False):
            """加入一张未确认报价并记录独立核对用的源输入。"""
            partner = partners[partner_index]
            reference = f"M4HVR-{marker}-{'IN' if in_target_window else 'OUT'}-{order_index:03d}"
            line_commands, line_blueprints = _build_line_commands(products, product_prices, order_index)
            vals_list.append(
                {
                    "partner_id": partner.id,
                    "partner_invoice_id": partner.id,
                    "partner_shipping_id": partner.id,
                    "company_id": company.id,
                    "user_id": user.id,
                    "pricelist_id": pricelist.id,
                    "client_order_ref": reference,
                    "date_order": datetime.combine(order_date, time(hour=9 + order_index % 8)).strftime("%Y-%m-%d %H:%M:%S"),
                    "order_line": line_commands,
                }
            )
            order_blueprints.append(
                {
                    "partner_id": partner.id,
                    "partner_name": partner.name,
                    "reference": reference,
                    "date": order_date.isoformat(),
                    "target_window": in_target_window,
                    "target_state": "sent" if sent else "draft",
                    "lines": line_blueprints,
                }
            )

        # 148 张目标 draft 报价跨越多日、三个客户，且每张都有产品明细。
        for index in range(148):
            add_order(index + 1, index % 3, base_date + timedelta(days=index % 10), True)
        # 同日期的 sent 报价用于检查状态约束；不会发送邮件。
        sent_start = 149
        for index in range(12):
            add_order(sent_start + index, index % 3, base_date + timedelta(days=index % 10), True, sent=True)
        # 区间外 draft 报价用于检查日期约束。
        outside_start = 161
        for index in range(15):
            add_order(outside_start + index, index % 3, date(2026, 10, 15) + timedelta(days=index), False)

        created_orders = sale_model.create(vals_list)
        for order, blueprint in zip(created_orders, order_blueprints):
            if blueprint["target_state"] == "sent":
                order.action_quotation_sent()
            blueprint["id"] = order.id
            blueprint["number"] = order.name
            blueprint["state"] = order.state
            blueprint["amount_untaxed"] = order.amount_untaxed
            blueprint["line_ids"] = order.order_line.ids
            for line, line_blueprint in zip(order.order_line, blueprint["lines"]):
                line_blueprint.update(
                    {
                        "id": line.id,
                        "product_name": line.product_id.display_name,
                        "subtotal": line.price_subtotal,
                    }
                )
                expected_lines.append(
                    {
                        "id": line.id,
                        "order_id": order.id,
                        "product_id": line.product_id.id,
                        "product_name": line.product_id.display_name,
                        "quantity": line.product_uom_qty,
                        "subtotal": line.price_subtotal,
                    }
                )
            if blueprint["target_window"] and blueprint["state"] == "draft":
                expected_orders.append(blueprint)

        # 普通测试用户上下文可读性由 ORM ACL/Record Rules 实际判定，不使用 sudo。
        visible = sale_model.search_count(
            [
                ("client_order_ref", "like", f"M4HVR-{marker}-IN-%"),
                ("state", "=", "draft"),
                ("date_order", ">=", "2026-11-01 00:00:00"),
                ("date_order", "<", "2026-11-11 00:00:00"),
            ]
        )
        if visible != 148 or len(expected_orders) != 148:
            raise AssertionError(f"Expected 148 visible target draft orders; got {visible}.")

        by_customer_product = {}
        for order in expected_orders:
            for line in order["lines"]:
                key = (order["partner_name"], line["product_name"])
                aggregate = by_customer_product.setdefault(key, {"quantity": 0.0, "subtotal": 0.0})
                aggregate["quantity"] += line["quantity"]
                aggregate["subtotal"] += line["subtotal"]

        manifest = {
            "database": EXPECTED_DB,
            "fixture_marker": marker,
            "test_user_id": user.id,
            "company_id": company.id,
            "date_window": ["2026-11-01", "2026-11-10"],
            "target_order_count": 148,
            "sent_decoy_count": 12,
            "outside_window_draft_count": 15,
            "total_order_count": len(created_orders),
            "target_detail_count": sum(len(order["lines"]) for order in expected_orders),
            "target_orders": expected_orders,
            "target_lines": [line for line in expected_lines if line["order_id"] in {order["id"] for order in expected_orders}],
            "summary_by_customer_product": [
                {"customer": customer, "product": product, **values}
                for (customer, product), values in sorted(by_customer_product.items())
            ],
            "all_fixture_order_ids": created_orders.ids,
            "all_fixture_partner_ids": partners.ids,
            "all_fixture_template_ids": templates.ids,
            "fixture_pricelist_id": pricelist.id,
        }
        raw = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()

    # Odoo 由最外层事务提交；不能在 savepoint 作用域中显式 commit。
    temp_path = ORACLE_PATH.with_suffix(".json.tmp")
    temp_path.write_text(raw, encoding="utf-8")
    try:
        env.cr.commit()
        temp_path.replace(ORACLE_PATH)
    except Exception:
        if temp_path.exists():
            temp_path.unlink()
        raise
    print(
        json.dumps(
            {
                "result": "created",
                "database": EXPECTED_DB,
                "fixture_marker": marker,
                "test_user_id": user.id,
                "target_order_count": manifest["target_order_count"],
                "target_detail_count": manifest["target_detail_count"],
                "total_order_count": manifest["total_order_count"],
                "oracle_sha256": digest,
            },
            ensure_ascii=False,
        )
    )


prepare_fixture(env)
