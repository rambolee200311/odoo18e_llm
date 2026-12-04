"""本脚本或辅助模块用于 Office Engine 项目证据目录中的 `main` 检查、测试或结果整理。"""
import logging

from odoo import http
from odoo.http import request


_logger = logging.getLogger(__name__)
_ALLOWED_FIELDS = {"partner_id.name", "amount_total"}


class TVOfficeM2Controller(http.Controller):
    """封装 `TVOfficeM2Controller` 对应的功能、状态或数据结构。"""
    @http.route(
        "/tv_office_m2_owl/validate_selection",
        type="json",
        auth="user",
        methods=["POST"],
    )
    def validate_selection(self, field_key=None):
        """校验 `validate_selection` 所标识的输入、状态或结果。参数：`field_key`：参与该处理的输入值，具体格式沿用现有调用约定。 返回：返回当前实现读取、校验或计算得到的结果；异常遵循现有错误契约传播。"""
        accepted = isinstance(field_key, str) and field_key in _ALLOWED_FIELDS
        _logger.info(
            "TV_M2_003_RPC uid=%s field_key=%s accepted=%s",
            request.env.uid,
            field_key if isinstance(field_key, str) else "<invalid-type>",
            accepted,
        )
        return {"accepted": accepted, "field_key": field_key if accepted else False}
