"""使用系统 pytest 隔离加载 Responses Adapter 的离线 SDK Mock 契约测试。"""

from pathlib import Path
import sys
import types

root = Path(__file__).resolve().parents[5]
venv_site = root / "venv/lib/python3.11/site-packages"
if str(venv_site) not in sys.path:
    sys.path.insert(0, str(venv_site))
addon = root / "odoo-llm/llm_openai"

# 在 pytest collection 前遮蔽 Odoo addon 包初始化；测试模块直接导入真实 Adapter 源文件。
for name, path in {
    "llm_openai": addon,
    "llm_openai.tests": addon / "tests",
}.items():
    module = types.ModuleType(name)
    module.__path__ = [str(path)]
    module.__package__ = name
    sys.modules[name] = module

import pytest

raise SystemExit(pytest.main([
    "--import-mode=importlib",
    "-q",
    "--tb=short",
    str(addon / "tests/test_responses_adapter.py"),
]))
