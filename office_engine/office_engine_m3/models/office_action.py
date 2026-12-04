"""本模块实现 Office Engine 中 `office_action` 对应的 Odoo 模型扩展与业务处理。"""
from copy import deepcopy

from odoo import models
from odoo.addons.llm_tool.decorators import llm_tool
from odoo.addons.office_engine_m2.models.office_mapping_tools import (
    LLMThreadOfficeTools as M2OfficeTools,
)

from ..services.export_orchestrator import execute_export_records

_BASE_OFFICE_SCHEMA = deepcopy(M2OfficeTools.office._llm_tool_schema)


class OfficeMappingToolM3(models.AbstractModel):
    """封装 `OfficeMappingToolM3` 对应的功能、状态或数据结构。"""
    _inherit = "office.mapping.tool"

    @llm_tool(
        name="office",
        schema=_BASE_OFFICE_SCHEMA,
        destructive_hint=True,
        description=(
            "The existing Office file lifecycle facade. Use edit for workbook changes that do not need full Collector collection; use export_records for complete planned Odoo datasets, with workbook_source=new, current, or upload. Use upload when the current Thread's raw private XLSX should be filled from Odoo data. "
            "For create, edit, and export_records, new Agent calls should pass optional effective_task as the full current business task; older calls may omit it. "
            "action=export_records collects authorized records and returns a Candidate requiring explicit user acceptance."
        ),
    )
    def office(
        self,
        action: str,
        candidate_version_id: int | None = None,
        confirmation_required: bool | None = None,
        confirmation_reason: str | None = None,
        workbook_source: str | None = None,
        source_query: dict | None = None,
        collections: list[dict] | None = None,
        tables: list[dict] | None = None,
        verification_profile: str | None = None,
        sources: list[dict] | None = None,
        effective_task: str | None = None,
    ) -> dict:
        """分发既有 Office 操作及导出。

        参数：``action`` 决定路由；``effective_task`` 可选，承载 Agent 整合后的完整
        当前业务任务。返回：对应 M2/M3 可信服务的原有结果；任务文本不充当权限或确认。
        """
        # `action` 是调用方明确选择的操作契约。M3 Schema 为兼容 Provider
        # 要求带上可空的导出参数；这些参数的存在（甚至为空对象）不能把纯编辑
        # 改道为数据导出，否则会无故要求 tables plan 并重新收集 Odoo 数据。
        if action != "export_records":
            return super().office(
                action,
                candidate_version_id=candidate_version_id,
                confirmation_required=confirmation_required,
                confirmation_reason=confirmation_reason,
                effective_task=effective_task,
            )
        thread, tool_message = self._office_tool_context()
        try:
            return execute_export_records(
                self.env,
                thread,
                tool_message,
                workbook_source=workbook_source,
                source_query=source_query,
                collections=collections or [],
                tables=tables,
                verification_profile=verification_profile,
                sources=sources,
                effective_task=effective_task,
            )
        except Exception as exc:
            from odoo.exceptions import AccessError, ValidationError
            from .retriever_errors import RetrieverToolError

            if isinstance(exc, AccessError):
                raise
            if isinstance(exc, ValidationError):
                return {
                    "status": "failed",
                    "operation_status": "export_rejected",
                    "operation_executed": False,
                    "action": "export_records",
                    "error_code": "export_plan_or_integrity_invalid",
                    "message": str(exc),
                }
            if isinstance(exc, RetrieverToolError):
                return {
                    "status": "failed",
                    "operation_status": "export_query_failed",
                    "operation_executed": False,
                    "action": "export_records",
                    "error_code": getattr(exc, "error_code", "QUERY_FAILED"),
                    "diagnostic_id": getattr(exc, "diagnostic_id", False),
                    "message": str(exc),
                }
            raise
