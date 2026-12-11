import json
from urllib.parse import urlparse

from odoo import http
from odoo.addons.web.controllers.dataset import DataSet
from odoo.addons.web.controllers.export import CSVExport, ExcelExport
from odoo.http import request


_AGENT_READ_METHODS = {"web_search_read", "web_read_group", "web_read"}
# Odoo's standard Export dialog reads saved export presets as UI metadata.
# This request uses the current page context, but it is not a read of the
# Agent Action's business model; the actual export endpoint is checked below.
_STANDARD_ACTION_SUPPORT_RPCS = {("ir.exports", "search_read")}


def _same_origin_referer_path():
    referer = request.httprequest.referrer
    if not isinstance(referer, str) or not referer:
        return None
    parsed = urlparse(referer)
    if parsed.netloc and parsed.netloc.lower() != request.httprequest.host.lower():
        return None
    return parsed.path


def _resolve_agent_action(model_name, context):
    return request.env["wd.agent.view.generator"]._resolve_agent_action(
        model_name,
        client_context=context,
        referer_path=_same_origin_referer_path(),
    )


def _check_agent_export(data):
    try:
        params = json.loads(data)
    except (TypeError, ValueError):
        return
    if not isinstance(params, dict) or not isinstance(params.get("model"), str):
        return
    context = params.get("context") if isinstance(params.get("context"), dict) else {}
    action = _resolve_agent_action(params["model"], context)
    if not action or action["is_dataset"]:
        return
    access = request.env["wd.agent.access"]
    access._check_model_operation(params["model"], "read")
    access._check_export_relation_fields(params["model"], params.get("fields", []))


class AgentAwareDataSet(DataSet):
    """Narrowly enforce Agent Object Read on Agent-origin native List RPCs."""

    @http.route()
    def call_kw(self, model, method, args, kwargs, path=None):
        if (model, method) in _STANDARD_ACTION_SUPPORT_RPCS:
            return super().call_kw(model, method, args, kwargs, path=path)
        call_kwargs = kwargs if isinstance(kwargs, dict) else {}
        context = call_kwargs.get("context") if isinstance(call_kwargs.get("context"), dict) else {}
        action = _resolve_agent_action(model, context)
        if action and method in _AGENT_READ_METHODS and not action["is_dataset"]:
            request.env["wd.agent.view.generator"]._check_agent_rpc_request(
                model, method, args, call_kwargs,
            )
        result = super().call_kw(model, method, args, kwargs, path=path)
        if action and method in _AGENT_READ_METHODS:
            request.env["wd.agent.view.generator"]._check_agent_rpc_result(
                model, method, args, call_kwargs, result,
            )
        return result


class AgentAwareCSVExport(CSVExport):
    @http.route()
    def web_export_csv(self, data):
        _check_agent_export(data)
        return super().web_export_csv(data)


class AgentAwareExcelExport(ExcelExport):
    @http.route()
    def web_export_xlsx(self, data):
        _check_agent_export(data)
        return super().web_export_xlsx(data)
