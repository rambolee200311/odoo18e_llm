"""核对 HVR-07 出库订单上的发货、收货及送货方关系。"""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path.cwd() / "office_engine/docs/implementation/evidence/CC-M4-08/HVR07_GPT6_SOL_FINAL_20261203"
ORDER_NUMBER = "OO202611092750"
USER_ID = 2


def run(env):
    """以普通用户通过 ORM 读取订单关系和可见联系人地址，不使用 sudo。"""
    if env.cr.dbname != "odoo18e_llm":
        raise RuntimeError("拒绝在验收开发库之外执行 Oracle 查询。")
    user_env = env(user=USER_ID)
    model = user_env["world.depot.outbound.order"]
    order = model.search([("billno", "=", ORDER_NUMBER)], limit=2)
    if len(order) != 1:
        raise RuntimeError(f"订单唯一性校验失败：{len(order)} 条。")

    fields = ["consignee_id", "unload_company", "delivery_partner_id", "owner", "delivery_company", "delivery_street", "delivery_city", "delivery_zip", "delivery_country_id"]
    result = {"database": env.cr.dbname, "user_id": USER_ID, "used_sudo": False, "order_id": order.id, "order_number": ORDER_NUMBER, "relations": {}}
    for field_name in fields:
        if field_name not in model._fields:
            continue
        field = model._fields[field_name]
        value = order[field_name]
        entry = {"field_type": field.type, "comodel_name": getattr(field, "comodel_name", None)}
        if getattr(value, "_name", None):
            entry["records"] = []
            for related in value:
                row = {"id": related.id, "display_name": related.display_name}
                if related._name == "res.partner":
                    for attr in ["name", "street", "street2", "city", "zip", "country_id", "phone", "parent_id"]:
                        if attr in related._fields:
                            item = related[attr]
                            if getattr(item, "_name", None):
                                row[attr] = [{"id": x.id, "display_name": x.display_name} for x in item]
                            else:
                                row[attr] = item or False
                entry["records"].append(row)
        else:
            entry["value"] = value or False
        result["relations"][field_name] = entry

    path = ROOT / "oracle_parties.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"saved": str(path), "relations": result["relations"]}, ensure_ascii=False))


run(env)
