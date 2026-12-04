import hashlib, json, time
from types import SimpleNamespace
from io import BytesIO
from pathlib import Path
from openpyxl import Workbook, load_workbook
from odoo.addons.office_engine_m2.services.edit_orchestrator import _provider_dependencies, _provider_instruction

model = env["llm.model"].search([("name", "=", "gpt-5.6-luna")], limit=1)
if not model:
    raise RuntimeError("Configured test model unavailable")
deps = _provider_dependencies(env, SimpleNamespace(model_id=model))
if not deps:
    raise RuntimeError("Trusted M2 Provider dispatch is not enabled/configured")
adapter, provider_client, model_name, limits = deps

# 合成任务来自多轮澄清/纠正后的有效业务任务，不含真实业务记录。
task = (
    "为 Cedar 项目制作 2026 年第一季度仓储 Excel，按订单日期统计，包含 1 月至 3 月。"
    "只包含已确认订单，排除服务类订单和测试项目；按产品单位数量统计，不按托盘数，也不按仓库拆分。"
    "工作簿包含月度汇总、入库明细、出库明细。汇总按月份、产品编码、产品名称分组，列出每月入库订单数、"
    "每月出库订单数、入库数量、出库数量和结余数量，结余等于入库减出库。明细按每个订单产品行一行，"
    "包含订单编号、订单日期、产品编码、产品名称、产品数量。上述条件已由用户澄清并确认；助手曾提出按仓库拆分，"
    "用户已明确纠正为不按仓库拆分。继续执行，不重复询问。"
)
inbound = [
    {"order": "IN-1001", "date": "2026-01-10", "product_code": "P-A", "product_name": "Alloy Bolt", "quantity": 10},
    {"order": "IN-1001", "date": "2026-01-10", "product_code": "P-B", "product_name": "Steel Nut", "quantity": 4},
    {"order": "IN-1002", "date": "2026-02-11", "product_code": "P-A", "product_name": "Alloy Bolt", "quantity": 7},
    {"order": "IN-1003", "date": "2026-03-12", "product_code": "P-A", "product_name": "Alloy Bolt", "quantity": 3},
]
outbound = [
    {"order": "OUT-2001", "date": "2026-01-14", "product_code": "P-A", "product_name": "Alloy Bolt", "quantity": 2},
    {"order": "OUT-2002", "date": "2026-02-15", "product_code": "P-A", "product_name": "Alloy Bolt", "quantity": 6},
    {"order": "OUT-2003", "date": "2026-03-16", "product_code": "P-B", "product_name": "Steel Nut", "quantity": 1},
]
context = {
    "results": [
        {"operation": "search", "status": "success", "source": "synthetic_authorized_retriever_result", "records": inbound},
        {"operation": "search", "status": "success", "source": "synthetic_authorized_retriever_result", "records": outbound},
    ]
}
instruction = _provider_instruction(task, context)
assert task in instruction
assert "排除服务类订单和测试项目" in instruction and "不按仓库拆分" in instruction

wb = Workbook()
ws = wb.active
ws.title = "起始工作簿"
ws.append(["Synthetic workbook carrier"])
source = BytesIO()
wb.save(source)
source_bytes = source.getvalue()
source_sha = hashlib.sha256(source_bytes).hexdigest()
started = time.monotonic()
result = adapter.execute(
    provider_client=provider_client,
    model=model_name,
    input_xlsx=source_bytes,
    instruction=instruction,
    limits=limits,
    operation="edit",
    input_sha256=source_sha,
    correlation_id="tv-m2-effective-task-20261201",
)
elapsed_ms = round((time.monotonic() - started) * 1000)
summary = {
    "environment": "odoo18e_llm",
    "provider": model.provider_id.name,
    "model": model_name,
    "operation": "edit",
    "task_sha256": hashlib.sha256(task.encode()).hexdigest(),
    "instruction_sha256": hashlib.sha256(instruction.encode()).hexdigest(),
    "instruction_contains_effective_task": task in instruction,
    "source_xlsx_sha256": source_sha,
    "operation_status": getattr(result, "operation_status", None),
    "candidate_filename": getattr(result, "candidate_filename", None),
    "candidate_bytes": len(result.candidate_bytes) if isinstance(getattr(result, "candidate_bytes", None), bytes) else None,
    "candidate_sha256": hashlib.sha256(result.candidate_bytes).hexdigest() if isinstance(getattr(result, "candidate_bytes", None), bytes) else None,
    "usage": getattr(result, "usage", None),
    "tool_call_ids": getattr(result, "tool_call_ids", None),
    "cleanup_state": getattr(result, "cleanup_state", None),
    "elapsed_ms": elapsed_ms,
    "error": str(getattr(result, "error", ""))[:1000] if getattr(result, "error", None) else None,
}
if isinstance(getattr(result, "candidate_bytes", None), bytes):
    out = Path('/private/tmp/TV_M4_Current_Task_Context_M2_candidate.xlsx')
    out.write_bytes(result.candidate_bytes)
    os.chmod(out, 0o600)
    check = load_workbook(BytesIO(result.candidate_bytes), read_only=True, data_only=True)
    summary["sheet_names"] = check.sheetnames
    summary["nonempty_rows_by_sheet"] = {
        sheet.title: sum(1 for row in sheet.iter_rows(values_only=True) if any(cell is not None for cell in row)) - 1
        for sheet in check.worksheets
    }
    summary["candidate_path"] = str(out)
audit = Path('/private/tmp/TV_M4_Current_Task_Context_M2_audit.json')
audit.write_text(json.dumps({"summary": summary, "task": task, "instruction": instruction}, ensure_ascii=False, indent=2))
os.chmod(audit, 0o600)
print(json.dumps(summary, ensure_ascii=False))
env.cr.rollback()
