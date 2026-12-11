import unittest
import importlib.util
from pathlib import Path
import xml.etree.ElementTree as ET

_UTILS_PATH = Path(__file__).parents[2] / "wd_agent" / "models" / "view_generator_utils.py"
_SPEC = importlib.util.spec_from_file_location("view_generator_utils", _UTILS_PATH)
_UTILS = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_UTILS)


class TestViewGenerator(unittest.TestCase):
    def test_order_is_normalized_and_stable(self):
        self.assertEqual(
            _UTILS.normalize_order("default_code DESC, name asc"),
            "default_code desc, name asc, id asc",
        )
        self.assertEqual(_UTILS.normalize_order("id desc"), "id desc")
        self.assertEqual(_UTILS.normalize_order(""), "id asc")

    def test_order_rejects_non_orm_order_expression(self):
        with self.assertRaises(ValueError):
            _UTILS.normalize_order("name desc; delete from ir_ui_view")

    def test_list_arch_has_requested_columns_and_read_only_behavior(self):
        arch = _UTILS.build_list_arch(
            ["default_code", "name", "barcode"], "default_code asc, id asc"
        )
        root = ET.fromstring(arch)
        self.assertEqual(root.tag, "list")
        self.assertEqual(root.attrib["default_order"], "default_code asc, id asc")
        self.assertEqual(root.attrib["create"], "false")
        self.assertEqual(root.attrib["edit"], "false")
        self.assertEqual(root.attrib["delete"], "false")
        self.assertEqual([node.attrib["name"] for node in root], ["default_code", "name", "barcode"])

    def test_expiry_selector_is_owner_and_marker_scoped(self):
        self.assertEqual(
            _UTILS.expired_resource_domain("[BeeSmart Agent View]", 23, "2026-01-01 00:00:00"),
            [
                ("name", "like", "[BeeSmart Agent View]%"),
                ("create_uid", "=", 23),
                ("create_date", "<", "2026-01-01 00:00:00"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
