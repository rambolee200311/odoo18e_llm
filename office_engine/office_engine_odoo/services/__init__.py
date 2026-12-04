"""本模块初始化 `office_engine_odoo/services` 包，并集中导入该包需要公开注册的组件。"""
from .attachment_identity import inspect_attachment_identity

__all__ = ["inspect_attachment_identity"]
