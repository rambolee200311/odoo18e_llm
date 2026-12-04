"""验证静默 Retriever 消息的可见性边界及审计保留行为。"""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from odoo import api
from odoo.exceptions import UserError
from odoo.http import Response
from odoo.modules.registry import Registry
from odoo.tests import TransactionCase

from odoo.addons.llm_thread.models.llm_thread import LLMThread as NativeThread
from odoo.addons.office_engine_m2.tests.support import (
    XLSX_MIMETYPE,
    WorkbookVersionFixtures,
    synthetic_xlsx,
)
from odoo.addons.office_engine_m3.controllers.llm_thread import (
    OfficeM4LLMThreadController,
    defer_sse_events_until_source_exhausted,
)
from odoo.addons.office_engine_m3.models.llm_thread import _BUSINESS_MAPPING_PROMPT_DIR
from odoo.addons.llm_thread.controllers.main import LLMThreadController


class TestSilentRetrieval(WorkbookVersionFixtures, TransactionCase):
    """验证 Retriever 静默可见性、当前任务指引与 M2/M3 附件兼容行为。"""
    @classmethod
    def setUpClass(cls):
        """创建非流式路径测试所用的 GPT-5 模型记录。"""
        super().setUpClass()
        cls.gpt5_model = cls.env["llm.model"].create(
            {
                "name": "gpt-5.6-cc-m3-03-test",
                "provider_id": cls.provider.id,
                "model_use": "chat",
            }
        )

    def _thread(self, *, gpt5=True):
        thread = self.env["llm.thread"].create(
            {
                "name": "M3 silent retrieval " + uuid4().hex,
                "provider_id": self.provider.id,
                "model_id": self.gpt5_model.id if gpt5 else self.model.id,
            }
        )
        thread._office_bind_tools()
        return thread

    def test_non_stream_sse_waits_until_source_transaction_finishes(self):
        """确认 Odoo 提交 assistant 消息并运行 postcommit 后才释放 SSE。"""
        state = {"postcommit_called": False, "message_id": None}

        def source_events():
            """在独立 Odoo Cursor 中持久化消息，再注册提交回调并产生事件。"""
            with Registry(self.env.cr.dbname).cursor() as cursor:
                isolated_env = api.Environment(cursor, self.env.uid, {})
                message = isolated_env["mail.message"].create({
                    "model": "res.partner",
                    "res_id": self.env.user.partner_id.id,
                    "llm_role": "assistant",
                    "message_type": "comment",
                    "body": "Synthetic committed final answer.",
                })
                state["message_id"] = message.id
                cursor.postcommit.add(lambda: state.__setitem__("postcommit_called", True))
                yield f'data: {{"type":"message_create","message_id":{message.id}}}\n\n'.encode()

        try:
            deferred = defer_sse_events_until_source_exhausted(source_events())
            first_chunk = next(deferred)

            self.assertTrue(state["postcommit_called"])
            with Registry(self.env.cr.dbname).cursor() as cursor:
                isolated_env = api.Environment(cursor, self.env.uid, {})
                durable = isolated_env["mail.message"].browse(state["message_id"]).exists()
                self.assertTrue(durable)
                self.assertIn("Synthetic committed final answer.", str(durable.body))
            self.assertEqual(
                first_chunk,
                f'data: {{"type":"message_create","message_id":{state["message_id"]}}}\n\n'.encode(),
            )
        finally:
            if state["message_id"]:
                with Registry(self.env.cr.dbname).cursor() as cursor:
                    api.Environment(cursor, self.env.uid, {})["mail.message"].browse(
                        state["message_id"]
                    ).unlink()

    def test_non_stream_sse_discards_uncommitted_events_on_source_failure(self):
        """确认未提交消息回滚，postcommit 不触发且 SSE 丢弃暂存事件。"""
        state = {"postcommit_called": False, "message_id": None}

        def broken_events():
            """写入消息、注册提交回调，再抛错令实际 Cursor 上下文回滚。"""
            with Registry(self.env.cr.dbname).cursor() as cursor:
                isolated_env = api.Environment(cursor, self.env.uid, {})
                message = isolated_env["mail.message"].create({
                    "model": "res.partner",
                    "res_id": self.env.user.partner_id.id,
                    "llm_role": "assistant",
                    "message_type": "comment",
                    "body": "Synthetic answer must roll back.",
                })
                state["message_id"] = message.id
                cursor.postcommit.add(lambda: state.__setitem__("postcommit_called", True))
                yield f'data: {{"type":"message_create","message_id":{message.id}}}\n\n'.encode()
                raise RuntimeError("synthetic transaction failure")

        deferred = defer_sse_events_until_source_exhausted(broken_events())
        with self.assertRaisesRegex(RuntimeError, "synthetic transaction failure"):
            next(deferred)
        self.assertFalse(state["postcommit_called"])
        with Registry(self.env.cr.dbname).cursor() as cursor:
            isolated_env = api.Environment(cursor, self.env.uid, {})
            self.assertFalse(isolated_env["mail.message"].browse(state["message_id"]).exists())

    def test_postcommit_notification_failure_keeps_persisted_message_readable(self):
        """确认成功、澄清和失败消息在 postcommit 通知异常后均持久可读。"""
        message_ids = []

        def failing_notification():
            """模拟提交完成后由 Odoo postcommit 队列运行失败的通知。"""
            raise RuntimeError("synthetic postcommit notification failure")

        try:
            for body, is_error in (
                ("Synthetic successful final answer remains durable.", False),
                ("Synthetic clarification remains durable.", False),
                ("Synthetic final failure remains durable.", True),
            ):
                with self.subTest(body=body):
                    with self.assertRaisesRegex(RuntimeError, "postcommit notification failure"):
                        with Registry(self.env.cr.dbname).cursor() as cursor:
                            isolated_env = api.Environment(cursor, self.env.uid, {})
                            message = isolated_env["mail.message"].create({
                                "model": "res.partner",
                                "res_id": self.env.user.partner_id.id,
                                "llm_role": "assistant",
                                "message_type": "comment",
                                "body": body,
                                "is_error": is_error,
                            })
                            message_ids.append(message.id)
                            cursor.postcommit.add(failing_notification)

                    with Registry(self.env.cr.dbname).cursor() as cursor:
                        isolated_env = api.Environment(cursor, self.env.uid, {})
                        durable = isolated_env["mail.message"].browse(message_ids[-1]).exists()
                        self.assertTrue(durable)
                        self.assertIn(body, str(durable.body))
        finally:
            if message_ids:
                with Registry(self.env.cr.dbname).cursor() as cursor:
                    isolated_env = api.Environment(cursor, self.env.uid, {})
                    isolated_env["mail.message"].browse(message_ids).unlink()

    def test_handoff_failure_final_answer_persists_and_is_visible_after_refetch(self):
        """通过本地 Provider 替身验证 handoff 失败后的真实 Thread 消息循环。"""
        database = self.env.cr.dbname
        thread_id = None
        provider_id = None
        model_id = None
        partner_id = None
        user_id = self.env.uid
        before_bus_ids = set(self.env["bus.bus"].search([]).ids)

        with TemporaryDirectory() as directory:
            audit_path = Path(directory) / "faults.jsonl"
            with Registry(database).cursor() as cursor:
                isolated_env = api.Environment(cursor, user_id, {})
                provider = isolated_env["llm.provider"].create({
                    "name": "CC-M4-03 handoff component " + uuid4().hex,
                    "service": "openai",
                })
                model = isolated_env["llm.model"].create({
                    "name": "gpt-5.6-cc-m4-03-component-" + uuid4().hex,
                    "provider_id": provider.id,
                    "model_use": "chat",
                })
                partner = isolated_env["res.partner"].create({
                    "name": "Synthetic handoff component " + uuid4().hex,
                    "email": "handoff-component@example.invalid",
                })
                thread = isolated_env["llm.thread"].create({
                    "name": "CC-M4-03 handoff persistence " + uuid4().hex,
                    "provider_id": provider.id,
                    "model_id": model.id,
                    "tool_ids": [(6, 0, isolated_env["llm.tool"].search([
                        ("name", "in", ["odoo_record_retriever", "office"]),
                    ]).ids)],
                })
                thread_id, provider_id, model_id, partner_id = thread.id, provider.id, model.id, partner.id
                fault_parameter = isolated_env["ir.config_parameter"].sudo()
                prior_fault = fault_parameter.get_param("office_engine.m4_tv.test_fault")
                fault_parameter.set_param("office_engine.m4_tv.test_fault", json.dumps({
                    "fault": "handoff_interruption",
                    "thread_id": thread.id,
                }))
                assistant_call = {
                    "id": "call-cc-m4-03-handoff-" + uuid4().hex[:8],
                    "type": "function",
                    "function": {
                        "name": "office",
                        "arguments": json.dumps({
                            "action": "export_records",
                            "workbook_source": "new",
                            "source_query": {
                                "model": "res.partner",
                                "domain": [["id", "=", partner.id]],
                                "fields": ["name", "email"],
                                "order": "id asc",
                            },
                            "collections": [],
                            "tables": [{
                                "name": "Records",
                                "source": "root",
                                "columns": [
                                    {"label": "Name", "source_field": "name"},
                                    {"label": "Email", "source_field": "email"},
                                ],
                            }],
                            "verification_profile": "record_projection",
                            "confirmation_required": False,
                        }),
                    },
                }
                provider_calls = []

                def provider_stub(model_record, messages, **kwargs):
                    """依次返回受控 Office Tool Call 和一条最终失败答复。"""
                    provider_calls.append(messages)
                    if len(provider_calls) == 1:
                        return {"content": "", "tool_calls": [assistant_call]}
                    return {
                        "content": "Excel 未生成：数据交接在创建 Candidate 前失败。",
                        "tool_calls": [],
                    }

                with TemporaryDirectory() as fault_audit_directory:
                    fault_audit_path = Path(fault_audit_directory) / "faults.jsonl"
                    with (
                        patch.dict("os.environ", {
                            "OFFICE_M4_TV_TEST_HOOKS": "1",
                            "OFFICE_M4_TV_FAULT_AUDIT_PATH": str(fault_audit_path),
                        }),
                        patch.object(type(model), "supports_streaming", False, create=True),
                        patch.object(type(model), "chat", provider_stub),
                        patch(
                            "odoo.addons.office_engine_m3.services.export_orchestrator._provider_dependencies",
                            return_value=(SimpleNamespace(calls=[]), object(), "synthetic-route-b", SimpleNamespace()),
                        ),
                    ):
                        events = list(thread.generate(
                            user_message_body="Export this synthetic record to Excel.",
                            attachment_ids=[],
                        ))
                    fault_rows = [
                        json.loads(line)
                        for line in fault_audit_path.read_text(encoding="utf-8").splitlines()
                        if line.strip()
                    ]
                final_events = [event for event in events if event.get("type") == "message_create"]
                self.assertEqual(len(provider_calls), 2)
                self.assertTrue(final_events)
                cursor.commit()

            # 关闭原 Cursor 后重新读取，模拟用户刷新或重新打开 Thread。
            with Registry(database).cursor() as cursor:
                reopened_env = api.Environment(cursor, user_id, {})
                reopened_thread = reopened_env["llm.thread"].browse(thread_id).exists()
                history = reopened_env["mail.message"]._message_fetch(
                    [("model", "=", "llm.thread"), ("res_id", "=", thread_id)],
                    limit=100,
                )["messages"]
                final = history.filtered(
                    lambda message: message.llm_role == "assistant"
                    and "Excel 未生成" in str(message.body)
                )
                tool_results = reopened_env["mail.message"].search([
                    ("model", "=", "llm.thread"),
                    ("res_id", "=", thread_id),
                    ("llm_role", "=", "tool"),
                ])
                versions = reopened_env["office.workbook.version"].search([("thread_id", "=", thread_id)])
                sessions = reopened_env["office.mapping.session"].search([("thread_id", "=", thread_id)])
                self.assertTrue(reopened_thread)
                self.assertEqual(len(final), 1)
                self.assertFalse(final[0].is_error)
                self.assertIn(final[0].id, history.ids)
                self.assertTrue(any(
                    (message.body_json or {}).get("result", {}).get("error_code") == "export_plan_or_integrity_invalid"
                    for message in tool_results
                ))
                self.assertFalse(versions)
                self.assertFalse(sessions)
                self.assertEqual(len(fault_rows), 1)
                self.assertEqual(fault_rows[0]["thread_id"], thread_id)
                self.assertEqual(fault_rows[0]["stage"], "after_complete_collection_before_hosted_ci")

            with Registry(database).cursor() as cursor:
                cleanup_env = api.Environment(cursor, user_id, {})
                cleanup_env["ir.config_parameter"].sudo().set_param("office_engine.m4_tv.test_fault", prior_fault or "")
                cleanup_env["llm.thread"].browse(thread_id).unlink()
                cleanup_env["llm.model"].browse(model_id).unlink()
                cleanup_env["llm.provider"].browse(provider_id).unlink()
                cleanup_env["res.partner"].browse(partner_id).unlink()
                new_bus = cleanup_env["bus.bus"].search([
                    ("create_uid", "=", user_id),
                    ("id", "not in", list(before_bus_ids)),
                ]) if before_bus_ids else cleanup_env["bus.bus"].search([("create_uid", "=", user_id)])
                if new_bus:
                    new_bus.unlink()
                cursor.commit()

    def test_office_generation_endpoint_defers_sse_after_parent_transaction(self):
        """确认已绑定非流式 Office Thread 的原端点输出经事务结束后才释放。"""
        thread = self._thread()
        state = {"source_finished": False}

        def parent_endpoint(controller, thread_id, message=None, attachment_ids=None, **kwargs):
            """模拟上游端点：事件生成器关闭时代表其 Cursor 已结束。"""
            def source_events():
                """产出一个可见 assistant 消息事件并记录事务完成边界。"""
                try:
                    yield b'data: {"type":"message_create"}\n\n'
                finally:
                    state["source_finished"] = True

            return Response(source_events(), direct_passthrough=True)

        fake_request = SimpleNamespace(env=self.env)
        with (
            patch("odoo.addons.office_engine_m3.controllers.llm_thread.request", fake_request),
            patch.object(LLMThreadController, "llm_thread_generate", parent_endpoint),
        ):
            response = OfficeM4LLMThreadController().llm_thread_generate(
                thread.id,
                message="Create an Excel spreadsheet from Odoo records.",
                attachment_ids=[],
            )
            chunks = list(response.response)

        self.assertTrue(state["source_finished"])
        self.assertEqual(chunks, [b'data: {"type":"message_create"}\n\n'])

    def test_thread_generate_route_preserves_native_eventsource_get(self):
        """确认下游 SSE 事务缓冲扩展仍允许原生 EventSource 使用 GET。"""
        router = self.env["ir.http"].routing_map().bind("localhost")
        endpoint, _values = router.match(
            "/llm/thread/generate",
            method="GET",
        )

        self.assertTrue(endpoint)

    def _unbound_thread(self):
        return self.env["llm.thread"].create(
            {
                "name": "M3 unbound export " + uuid4().hex,
                "provider_id": self.provider.id,
                "model_id": self.gpt5_model.id,
            }
        )

    def _post_upload(self, thread, filename, body):
        attachment = self.env["ir.attachment"].create({
            "name": filename,
            "type": "binary",
            "mimetype": XLSX_MIMETYPE,
            "raw": synthetic_xlsx(filename),
            "company_id": self.env.company.id,
            "public": False,
        })
        message = thread.message_post(
            body=body,
            llm_role="user",
            author_id=self.env.user.partner_id.id,
            attachment_ids=[attachment.id],
        )
        return message, attachment

    @staticmethod
    def _retriever_call(call_id="call-retriever"):
        return {
            "id": call_id,
            "type": "function",
            "function": {"name": "odoo_record_retriever", "arguments": "{}"},
        }

    def test_only_pure_retriever_messages_on_non_stream_office_route_are_marked(self):
        """只将纯 Retriever 内部调用标记为静默消息，混合工具和解释消息保持可见。"""
        thread = self._thread()
        assistant = thread.message_post(
            body="",
            body_json={"tool_calls": [self._retriever_call()]},
            llm_role="assistant",
            author_id=False,
        )
        retrieval = thread.message_post(
            body="Executing odoo_record_retriever",
            body_json={
                "type": "tool_execution",
                "tool_name": "odoo_record_retriever",
                "status": "requested",
            },
            llm_role="tool",
            author_id=False,
        )
        mixed = thread.message_post(
            body="",
            body_json={"tool_calls": [self._retriever_call(), {
                "id": "call-office",
                "type": "function",
                "function": {"name": "office", "arguments": "{}"},
            }]},
            llm_role="assistant",
            author_id=False,
        )
        explanatory = thread.message_post(
            body="I am checking these records.",
            body_json={"tool_calls": [self._retriever_call("call-explained")]},
            llm_role="assistant",
            author_id=False,
        )
        error = thread.message_post(
            body="Retriever failed",
            body_json={
                "type": "tool_execution",
                "tool_name": "odoo_record_retriever",
                "status": "error",
                "error": "ACCESS_DENIED: synthetic",
            },
            llm_role="tool",
            author_id=False,
            is_error=True,
        )
        self.assertTrue(assistant.llm_silent_retrieval)
        self.assertTrue(retrieval.llm_silent_retrieval)
        self.assertEqual(thread._notify_thread(retrieval), [])
        self.assertEqual(
            thread._notify_thread(
                retrieval,
                msg_vals={
                    "llm_silent_retrieval": True,
                    "partner_ids": [self.env.user.partner_id.id],
                },
            ),
            [],
        )
        self.assertFalse(mixed.llm_silent_retrieval)
        self.assertFalse(explanatory.llm_silent_retrieval)
        self.assertFalse(error.llm_silent_retrieval)
        self.assertTrue(thread._office_m3_is_non_streaming_office_route())

        active_non_gpt_thread = self._thread(gpt5=False)
        active_non_gpt_thread.message_post(
            body="Create an Excel spreadsheet from the requested records.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )
        active_route = active_non_gpt_thread.message_post(
            body="",
            body_json={"tool_calls": [self._retriever_call("call-active-route")]},
            llm_role="assistant",
            author_id=False,
        )
        self.assertTrue(active_route.llm_silent_retrieval)
        self.assertTrue(active_non_gpt_thread._office_m3_is_non_streaming_office_route())

        streaming_thread = self._thread(gpt5=False)
        visible_route = streaming_thread.message_post(
            body="",
            body_json={"tool_calls": [self._retriever_call("call-visible-stream")]},
            llm_role="assistant",
            author_id=False,
        )
        self.assertFalse(visible_route.llm_silent_retrieval)
        self.assertFalse(streaming_thread._office_m3_is_non_streaming_office_route())

    def test_discuss_history_hides_only_marked_messages_and_keeps_rows(self):
        """确认 Discuss 历史隐藏静默内容时仍保留其记录行及其他可见消息。"""
        thread = self._thread()
        user_message = thread.message_post(
            body="Read the synthetic record.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )
        retrieval = thread.message_post(
            body="Executing odoo_record_retriever",
            body_json={
                "type": "tool_execution",
                "tool_name": "odoo_record_retriever",
                "status": "completed",
                "result": {"status": "success", "records": []},
            },
            llm_role="tool",
            author_id=False,
        )
        final = thread.message_post(
            body="No matching records were found.",
            llm_role="assistant",
            author_id=False,
        )
        self.assertTrue(retrieval.llm_silent_retrieval)
        self.assertTrue(retrieval.exists())
        self.assertEqual(retrieval.body_json["result"]["status"], "success")
        self.assertIn(retrieval, thread._get_context_messages())

        result = self.env["mail.message"]._message_fetch(
            [("model", "=", "llm.thread"), ("res_id", "=", thread.id)],
            limit=100,
        )
        visible_ids = result["messages"].ids
        self.assertIn(user_message.id, visible_ids)
        self.assertIn(final.id, visible_ids)
        self.assertNotIn(retrieval.id, visible_ids)

    def test_sse_filter_keeps_tool_events_errors_and_visible_messages(self):
        """确认 SSE 只过滤静默消息事件，工具状态、错误及最终答复仍然发出。"""
        thread = self._thread()
        silent = thread.message_post(
            body="Executing Retriever",
            body_json={
                "type": "tool_execution",
                "tool_name": "odoo_record_retriever",
                "status": "completed",
                "result": {"status": "success", "records": []},
            },
            llm_role="tool",
            author_id=False,
        )
        visible = thread.message_post(body="Done.", llm_role="assistant", author_id=False)

        def source_events():
            """依次产生静默 Retriever 与可见 assistant 消息事件，供 SSE 过滤测试使用。"""
            yield {"type": "message_create", "message": {"id": silent.id}}
            yield {"type": "tool_succeeded", "tool_data": {"tool_name": "odoo_record_retriever"}}
            yield {"type": "message_update", "message": {"id": silent.id}}
            yield {"type": "message_create", "message": {"id": visible.id}}
            return "generation-result"

        iterator = thread._office_m3_filter_silent_events(source_events())
        emitted = []
        while True:
            try:
                emitted.append(next(iterator))
            except StopIteration as stop:
                self.assertEqual(stop.value, "generation-result")
                break
        self.assertEqual([event["type"] for event in emitted], ["tool_succeeded", "message_create"])
        self.assertEqual(emitted[-1]["message"]["id"], visible.id)

    def test_complete_export_route_requires_registry_discovery_before_search(self):
        """确认导出提示精简后仍保留必要发现、字段查询和 Collector 职责。"""
        thread = self._thread()
        thread.message_post(
            body="Export all matching records to Excel.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )
        kwargs = thread._prepare_chat_kwargs([], use_streaming=False)
        system_text = "\n".join(
            message.get("content", "")
            for message in kwargs.get("prepend_messages", [])
            if message.get("role") == "system"
        )
        self.assertIn("discover", system_text)
        self.assertIn("describe", system_text)
        self.assertIn("few read-only samples", system_text)
        self.assertIn("Collector performs full pagination and relation assembly", system_text)
        self.assertIn("Hosted Code Interpreter", system_text)
        self.assertIn("facts confirmed from source", system_text)
        self.assertIn("directly usable", system_text)
        self.assertIn("do not ask the user to reconfirm", system_text)
        self.assertIn("effective_task", system_text)
        self.assertNotIn("source_nodes[] MUST include every", system_text)
        self.assertLess(len(system_text), 7000)
    def test_business_mapping_assets_are_complete_and_loaded_only_for_task_aliases(self):
        """验证五份 Markdown 资产可独立扩充，且仅按用户任务别名选择相关内容。"""
        assets = sorted(_BUSINESS_MAPPING_PROMPT_DIR.glob("*.md"))
        self.assertEqual(len(assets), 5)

        thread = self._thread()
        task = "统计 Hoymiles 项目下的入库订单和出库订单。"
        thread.message_post(
            body=task,
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )
        loaded = thread._office_m3_business_mapping_messages(thread.get_llm_messages())
        loaded_text = "\n".join(message["content"] for message in loaded)

        self.assertIn("SEM-MAP-INBOUND-01", loaded_text)
        self.assertIn("SEM-MAP-OUTBOUND-01", loaded_text)
        self.assertIn("SEM-MAP-PROJECT-01", loaded_text)
        self.assertNotIn("SEM-MAP-STOCK-01", loaded_text)
        self.assertNotIn("SEM-MAP-CONTACT-01", loaded_text)
        self.assertIn("world.depot.inbound.order.products.pallet", loaded_text)
        self.assertIn("world.depot.outbound.order.pack.info", loaded_text)
        self.assertIn("source-confirmed models, relations, business meanings, and formulas are usable facts", loaded_text)
        self.assertIn("do not ask the user to reconfirm them", loaded_text)

    def test_business_mapping_prompts_cover_registry_edges_and_special_semantics(self):
        """防止预制 Mapping 漏掉已核实的关系边、领域别名和特殊计算口径。"""
        contents = {path.stem: path.read_text(encoding="utf-8") for path in _BUSINESS_MAPPING_PROMPT_DIR.glob("*.md")}
        self.assertEqual(set(contents), {"inbound_order", "outbound_order", "stock", "project", "contact"})

        expected_terms = {
            "inbound_order": [
                "入库", "收货", "world.depot", "inbound_order_product_ids",
                "inbound_order_product_pallet_ids", "inbound_order_product_id`（Many2one）",
                "父行.quantity = Σ(每条托盘子产品行.quantity × 父行.pallets)",
            ],
            "outbound_order": [
                "出库", "发货", "outbound_order_product_ids", "outbound_order_pack_ids",
                "outgoing_picking_lines", "weight_subtotal = (product.weight or 0) × (quantity or 0)",
                "并未乘 `count`", "stock.production.lot", "`_unknown`",
            ],
            "stock": [
                "库存", "现存量", "stock.quant.product_id`（Many2one）",
                "stock.move.line.product_uom_id", "stock.quant.package.inbound_order_id",
                "stock.move.inbound_order_product_pallet_id", "不是 ORM 可遍历关系",
            ],
            "project": [
                "项目", "客户项目", "project.project.category`（Many2one",
                "project.project.inbound_pick_type", "project.project.outbound_pick_type",
                "stock_report_date_mode", "不自动作为数据过滤",
            ],
            "contact": [
                "联系人", "供应商", "收货人", "res.partner.parent_id`（Many2one",
                "res.partner.child_ids`（One2many", "delivery_partner_id", "订单复制字段是下单时快照",
            ],
        }
        for mapping_name, phrases in expected_terms.items():
            for phrase in phrases:
                with self.subTest(mapping=mapping_name, phrase=phrase):
                    self.assertIn(phrase, contents[mapping_name])

        for text in contents.values():
            header = text.split("---", 2)[1]
            metadata = json.loads(header)
            self.assertEqual(metadata["version"], "1.1")
            self.assertTrue(metadata["aliases"])
            self.assertTrue(any(any("\u4e00" <= char <= "\u9fff" for char in alias) for alias in metadata["aliases"]))

    def test_business_mapping_is_not_triggered_by_assistant_or_tool_text(self):
        """确认技术模型名出现在 assistant/tool 内容中不会触发 Mapping 选择。"""
        thread = self._thread()
        history = [
            {"role": "user", "content": "Please summarize these notes."},
            {"role": "assistant", "content": "The model is world.depot.inbound.order."},
            {"role": "tool", "content": "Inbound Order metadata was returned."},
        ]
        self.assertEqual(thread._office_m3_business_mapping_messages(history), [])

    def test_no_mapping_match_keeps_existing_dynamic_discovery_unblocked(self):
        """确认未命中 Mapping 时仍可按需动态发现模型和字段。"""
        thread = self._thread()
        thread.message_post(
            body="Create an Excel workbook to summarize this general business note.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )
        kwargs = thread._prepare_chat_kwargs(thread.get_llm_messages(), use_streaming=False)
        system_text = "\n".join(
            item.get("content", "")
            for item in kwargs.get("prepend_messages", [])
            if item.get("role") == "system"
        )
        self.assertNotIn("SEM-MAP-", system_text)
        self.assertIn("discover", system_text)
        self.assertIn("describe", system_text)
        self.assertIn("few read-only samples", system_text)
        self.assertLess(len(system_text), 7000)
        self.assertIn("odoo_record_retriever", kwargs["tools"].mapped("name"))

    def test_invalid_mapping_front_matter_falls_back_without_blocking(self):
        """确认坏掉的单份 Mapping 只被跳过，原动态发现流程照常工作。"""
        thread = self._thread()
        with TemporaryDirectory() as temporary_directory:
            prompt_dir = Path(temporary_directory)
            (prompt_dir / "broken.md").write_text(
                "---\nnot valid json\n---\n# Broken mapping\n",
                encoding="utf-8",
            )
            with patch(
                "odoo.addons.office_engine_m3.models.llm_thread._BUSINESS_MAPPING_PROMPT_DIR",
                prompt_dir,
            ):
                self.assertEqual(
                    thread._office_m3_business_mapping_messages(
                        [{"role": "user", "content": "Please review the project."}]
                    ),
                    [],
                )

    def test_mapping_is_not_injected_when_retriever_is_not_bound(self):
        """确认纯工作簿编辑仍走原 Office 上下文，不附加业务 Mapping。"""
        thread = self._thread()
        office_tool = thread.tool_ids.filtered(lambda tool: tool.name == "office")
        thread.write({"tool_ids": [(6, 0, office_tool.ids)]})
        thread.message_post(
            body="Edit the outbound order workbook formatting.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )
        kwargs = thread._prepare_chat_kwargs(thread.get_llm_messages(), use_streaming=False)
        system_text = "\n".join(
            item.get("content", "")
            for item in kwargs.get("prepend_messages", [])
            if item.get("role") == "system"
        )
        self.assertNotIn("SEM-MAP-", system_text)
        self.assertIn("effective_task", system_text)

    def test_standalone_retriever_queries_keep_their_normal_query_capability(self):
        """确认 Office Collector 指引不会限制独立 Retriever 查询。"""
        thread = self._thread()
        retriever = thread.tool_ids.filtered(lambda tool: tool.name == "odoo_record_retriever")
        thread.write({"tool_ids": [(6, 0, retriever.ids)]})
        self.assertFalse(thread._office_is_active())
        kwargs = thread._prepare_chat_kwargs([], use_streaming=False)
        system_text = "\n".join(
            message.get("content", "")
            for message in kwargs.get("prepend_messages", [])
            if message.get("role") == "system"
        )
        self.assertIn("Use discover", system_text)
        self.assertIn("search for the user's records", system_text)
        self.assertIn("stable pagination", system_text)
        self.assertNotIn("Collector", system_text)
        self.assertLess(len(system_text), 1000)
    def test_multiturn_related_field_addition_keeps_data_dependency_guidance_in_agent_context(self):
        """确认精简指引仍覆盖多轮新增关联输出的完整数据依赖。"""
        thread = self._thread()
        first_request = "Create a new Excel workbook with each order's number, reference, and order date."
        followup = "In the same workbook, add the linked receipt's completion status and completion date."
        first_message = thread.message_post(body=first_request, llm_role="user", author_id=self.env.user.partner_id.id)
        second_message = thread.message_post(body=followup, llm_role="user", author_id=self.env.user.partner_id.id)
        self.assertTrue(thread._office_is_active())
        history = thread.get_llm_messages()
        kwargs = thread._prepare_chat_kwargs(history, use_streaming=False)
        system_text = "\n".join(
            message.get("content", "")
            for message in kwargs.get("prepend_messages", [])
            if message.get("role") == "system"
        )
        history_text = "\n".join(message.body or "" for message in history)
        self.assertIn(first_message, history)
        self.assertIn(second_message, history)
        self.assertIn(first_request, history_text)
        self.assertIn(followup, history_text)
        self.assertIn("latest explicit instruction overrides only conflicting details", system_text)
        self.assertIn("pass this task in `effective_task`", system_text)
        self.assertIn("raw field, and relation edge", system_text)
        self.assertIn("Collector performs full pagination and relation assembly", system_text)
        self.assertIn("Do not read or carry the full business dataset through Retriever", system_text)
        self.assertLess(len(system_text), 9000)
        self.assertNotIn("world.depot.inbound.order", system_text)
    def test_office_schema_explains_collections_for_many2one_target_attributes(self):
        """确认精简 Schema 保留关系收集和输出布局所需契约。"""
        office_tool = self.env["llm.tool"].search([("name", "=", "office")], limit=1)
        schema = office_tool.get_input_schema()
        collections_schema = schema["properties"]["collections"]
        collection_item = collections_schema["anyOf"][0]["items"]
        self.assertIn("Many2one target attributes", collections_schema["description"])
        self.assertIn("One2many/Many2many records", collections_schema["description"])
        self.assertIn("Each item is one edge", collections_schema["description"])
        self.assertIn("relation_field", collection_item["properties"])
        source_fields_schema = schema["properties"]["source_query"]["anyOf"][0]["properties"]["fields"]
        self.assertIn("Root fields from describe", source_fields_schema["description"])
        source_field_description = schema["properties"]["tables"]["anyOf"][0]["items"]["properties"]["columns"]["items"]["properties"]["source_field"]["description"]
        self.assertIn("collect its raw inputs in collections", source_field_description)
        self.assertIn("One relation edge", collection_item["description"])
        self.assertIn("Relation field on the parent model", collection_item["properties"]["relation_field"]["description"])
        self.assertIn("Related-model fields", collection_item["properties"]["fields"]["description"])
        self.assertIn("One2many inverse field", collection_item["properties"]["inverse_field"]["description"])
        self.assertIn("sources", schema["properties"])
        self.assertIn("tables", schema["properties"])
        self.assertIn("effective_task", schema["properties"])
        self.assertLess(len(json.dumps(schema, ensure_ascii=False)), 12000)
    def test_current_task_rules_preserve_latest_user_instruction_and_unmodified_constraints(self):
        """确认 Office 任务上下文保留原指令，并让最新指令只覆盖冲突项。"""
        thread = self._thread()
        original = thread.message_post(
            body="Export active companies under the named parent in this country created today, with their contacts, to Excel.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )
        thread.message_post(
            body="Change the status to inactive; keep the parent, country, date, and contact requirements.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )
        history = thread.get_llm_messages()
        kwargs = thread._prepare_chat_kwargs(history, use_streaming=False)
        system_text = "\n".join(
            message.get("content", "")
            for message in kwargs.get("prepend_messages", [])
            if message.get("role") == "system"
        )
        history_text = "\n".join(message.body or "" for message in history)
        self.assertIn(original, history)
        self.assertIn("Change the status to inactive", history_text)
        self.assertIn("latest explicit instruction overrides only conflicting details", system_text)
        self.assertIn("effective_task", system_text)
        self.assertIn("preserve all other user conditions", system_text)
        self.assertLess(len(system_text), 9000)
    def test_new_fileless_export_is_filtered_before_m2_binds_tools(self):
        """确认无源文件的新建导出请求在 M2 绑定工具前仍能识别正确路由。"""
        thread = self._unbound_thread()
        request = "Export all requested Odoo records to Excel."

        self.assertFalse(thread.tool_ids)
        self.assertFalse(thread._office_m3_is_non_streaming_office_route())
        self.assertTrue(thread._office_m3_is_non_streaming_office_generation(request, []))
        self.assertFalse(thread._office_m3_is_non_streaming_office_generation("Find one record", []))

    def test_chinese_organize_into_excel_request_binds_m3_export_tools_without_upload(self):
        """确认中文自然语言数据导出请求可绑定 M3 导出工具而无需上传源文件。"""
        thread = self._unbound_thread()
        request = (
            "请把 WorldDepot 项目下所有 outbound orders（出库订单）及每单的产品和数量整理成一个 Excel，"
            "包含订单号、Reference 和日期，并保持每条产品明细属于正确订单。"
        )

        self.assertTrue(thread._office_requests_fileless_workbook(request))
        self.assertTrue(thread._office_m3_is_non_streaming_office_generation(request, []))
        with patch.object(NativeThread, "generate", autospec=True, return_value=iter(())):
            list(thread.generate(request, attachment_ids=[]))
        thread.message_post(
            body=request,
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )
        kwargs = thread._prepare_chat_kwargs(thread.get_llm_messages(), use_streaming=False)
        self.assertEqual(set(kwargs["tools"].mapped("name")), {"office", "odoo_record_retriever"})
        prompt = "\n".join(
            item.get("content", "")
            for item in kwargs["prepend_messages"]
            if item.get("role") == "system"
        )
        self.assertIn("Use create for a blank workbook", prompt)
        self.assertIn('workbook_source="new"', prompt)
        self.assertIn('workbook_source="upload"', prompt)
        self.assertIn("raw uploaded XLSX", prompt)
        self.assertIn("full Collector collection", prompt)
        self.assertNotIn("call office(action='create') once", prompt)
        office_tool = kwargs["tools"].filtered(lambda tool: tool.name == "office")
        schema = office_tool.get_input_schema()
        self.assertIn("export_records", schema["properties"]["action"]["enum"])
        self.assertIn("explicit route", schema["properties"]["action"]["description"])
        self.assertIn("ordinary workbook edits need no tables plan", schema["properties"]["tables"]["description"])
        self.assertIn("workbook_source", schema["required"])
        self.assertNotIn("source_attachment_id", schema["properties"])

    def test_latest_upload_remains_available_after_more_than_100_user_messages(self):
        """确认附件上下文不受最近 25 条消息窗口限制。"""
        thread = self._unbound_thread()
        uploaded_message, attachment = self._post_upload(
            thread, "old-source.xlsx", "Please use this workbook."
        )
        for index in range(105):
            thread.message_post(
                body=f"Follow-up message {index}",
                llm_role="user",
                author_id=self.env.user.partner_id.id,
            )
        current_request = thread.message_post(
            body="Please continue editing this workbook.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )

        with patch.object(NativeThread, "generate", autospec=True, return_value=iter(())):
            list(thread.generate(current_request.body, attachment_ids=[]))

        found_message, found_attachment = thread._office_latest_upload()
        self.assertEqual(found_message, uploaded_message)
        self.assertEqual(found_attachment, attachment)
        self.assertIn(uploaded_message, thread.get_llm_messages())
        for _provider_turn in range(2):
            kwargs = thread._prepare_chat_kwargs(thread.get_llm_messages(), use_streaming=False)
            prompt = "\n".join(
                item.get("content", "")
                for item in kwargs["prepend_messages"]
                if item.get("role") == "system"
            )
            self.assertIn("old-source.xlsx", prompt)
            self.assertIn(f"message_id={uploaded_message.id}", prompt)
            self.assertIn(f"attachment_id={attachment.id}", prompt)
            self.assertIn("do not ask the user to upload it again", prompt)
            self.assertNotIn("base64", prompt.casefold())

    def test_explicit_historical_filename_overrides_latest_upload(self):
        """确认用户明确指定旧附件时优先使用该历史文件。"""
        thread = self._unbound_thread()
        old_message, old_attachment = self._post_upload(
            thread, "historical-source.xlsx", "Original upload."
        )
        latest_message, latest_attachment = self._post_upload(
            thread, "latest-source.xlsx", "Newer upload."
        )
        for index in range(105):
            thread.message_post(
                body=f"Follow-up message {index}",
                llm_role="user",
                author_id=self.env.user.partner_id.id,
            )
        request = thread.message_post(
            body="Use historical-source.xlsx for this edit, not the newer file.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )

        with patch.object(NativeThread, "generate", autospec=True, return_value=iter(())):
            list(thread.generate(request.body, attachment_ids=[]))

        found_message, found_attachment = thread._office_latest_upload()
        self.assertEqual(found_message, old_message)
        self.assertEqual(found_attachment, old_attachment)
        kwargs = thread._prepare_chat_kwargs(thread.get_llm_messages(), use_streaming=False)
        prompt = "\n".join(
            item.get("content", "")
            for item in kwargs["prepend_messages"]
            if item.get("role") == "system"
        )
        self.assertIn("Latest available attachment", prompt)
        self.assertIn("latest-source.xlsx", prompt)
        self.assertIn(f"message_id={latest_message.id}", prompt)
        self.assertIn(f"attachment_id={latest_attachment.id}", prompt)
        self.assertIn("User-selected historical attachment", prompt)
        self.assertIn("historical-source.xlsx", prompt)

    def test_silent_retrieval_messages_remain_in_provider_context(self):
        """确认静默只影响用户可见性，不会从后续 Provider 上下文删除工具记录。"""
        thread = self._thread()
        thread.message_post(
            body="Create an Excel workbook from Odoo records.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )
        assistant = thread.message_post(
            body="",
            body_json={"tool_calls": [self._retriever_call("call-context-check")]},
            llm_role="assistant",
            author_id=False,
        )
        tool_message = thread.message_post(
            body="Retriever result retained for the next model turn.",
            body_json={
                "type": "tool_execution",
                "tool_name": "odoo_record_retriever",
                "status": "requested",
            },
            llm_role="tool",
            author_id=False,
        )

        self.assertTrue(assistant.llm_silent_retrieval)
        self.assertTrue(tool_message.llm_silent_retrieval)
        context = thread.get_llm_messages()
        self.assertIn(assistant, context)
        self.assertIn(tool_message, context)

    def test_route_b_context_keeps_thread_user_messages_beyond_100_messages(self):
        """验证 Route B 长对话保留全部用户任务，同时只保留近期 assistant/tool 往返。"""
        from odoo.addons.office_engine_m2.services.mapping_service import create_fileless_session

        thread = self._thread()
        original = thread.message_post(
            body="Export confirmed orders for Project North during September, one row per order.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )
        create_fileless_session(
            self.env,
            thread_id=thread.id,
            intent_message_id=original.id,
        )
        clarification = thread.message_post(
            body="Use the order date and keep the original project and date range.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )
        unrelated = thread.message_post(
            body="Create a separate personal workbook about office supplies.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )

        old_assistant = False
        for index in range(55):
            assistant = thread.message_post(
                body=f"Old assistant interaction {index}.",
                llm_role="assistant",
                author_id=False,
            )
            tool = thread.message_post(
                body=f"Old tool interaction {index}.",
                llm_role="tool",
                author_id=False,
            )
            if index == 0:
                old_assistant = assistant

        recent_assistant = thread.message_post(
            body="The current export still uses the agreed project and date range.",
            llm_role="assistant",
            author_id=False,
        )
        recent_tool = thread.message_post(
            body="Current read-only query completed.",
            llm_role="tool",
            author_id=False,
        )
        latest = thread.message_post(
            body="Add a total column and keep every other condition unchanged.",
            llm_role="user",
            author_id=self.env.user.partner_id.id,
        )

        self.assertGreater(latest.id - original.id, 100)
        history = thread.get_llm_messages()
        self.assertIn(original, history)
        self.assertIn(clarification, history)
        self.assertIn(unrelated, history)
        self.assertIn(recent_assistant, history)
        self.assertIn(recent_tool, history)
        self.assertIn(latest, history)
        self.assertNotIn(old_assistant, history)
        self.assertLess(history.ids.index(original.id), history.ids.index(latest.id))

        kwargs = thread._prepare_chat_kwargs(history, use_streaming=False)
        prompt = "\n".join(
            message.get("content", "")
            for message in kwargs.get("prepend_messages", [])
            if message.get("role") == "system"
        )
        self.assertIn("For every Office create, edit, or export_records call, pass `effective_task`", prompt)
        self.assertIn("Before Office create, edit, or export_records, pass this task in `effective_task`", prompt)
        self.assertIn("effective_task", prompt)
        self.assertIn("latest explicit user instruction", prompt)
        self.assertEqual(kwargs["messages"], history)

    def test_office_only_tool_context_still_requests_effective_task(self):
        """验证未绑定 Retriever 时，Office Tool 仍要求传递完整当前任务。"""
        thread = self._thread()
        office = thread.tool_ids.filtered(lambda tool: tool.name == "office")
        thread.write({"tool_ids": [(6, 0, office.ids)]})

        kwargs = thread._prepare_chat_kwargs([], use_streaming=False)
        system_text = "\n".join(
            message.get("content", "")
            for message in kwargs.get("prepend_messages", [])
            if message.get("role") == "system"
        )

        self.assertIn("Before every Office create, edit, or export_records call", system_text)
        self.assertIn("effective_task", system_text)

    def test_retriever_error_stays_internal_and_final_failure_is_visible(self):
        """确认错误回执留在上下文，最终 assistant 失败说明仍对用户可见。"""
        thread = self._thread()
        call = self._retriever_call("call-will-fail")
        assistant = thread.message_post(
            body="",
            body_json={"tool_calls": [call]},
            llm_role="assistant",
            author_id=False,
        )
        tool_message = self.env["mail.message"].post_tool_call(call, thread_model=thread)
        self.assertTrue(assistant.llm_silent_retrieval)
        self.assertTrue(tool_message.llm_silent_retrieval)

        with patch.object(
            type(tool_message),
            "_execute_tool_with_context",
            side_effect=UserError("ACCESS_DENIED: synthetic denial"),
        ):
            internal_events = list(tool_message.execute_tool_call(thread_model=thread))

        self.assertEqual(tool_message.get_tool_data()["status"], "error")
        self.assertEqual(tool_message.get_tool_data()["error_code"], "ACCESS_DENIED")
        self.assertTrue(tool_message.llm_silent_retrieval)
        self.assertTrue(assistant.llm_silent_retrieval)
        self.assertTrue(any(event["type"] == "tool_failed" for event in internal_events))
        self.assertTrue(
            all(event["type"] not in {"message_create", "message_update"} for event in
                thread._office_m3_filter_silent_events(internal_events))
        )
        context = thread.get_llm_messages()
        self.assertIn(assistant, context)
        self.assertIn(tool_message, context)

        final_failure = thread.message_post(
            body="当前用户无权读取这些记录，因此本次任务未完成。",
            llm_role="assistant",
            author_id=False,
            is_error=True,
        )
        history = self.env["mail.message"]._message_fetch(
            [("model", "=", "llm.thread"), ("res_id", "=", thread.id)],
            limit=100,
        )["messages"]
        self.assertNotIn(assistant, history)
        self.assertNotIn(tool_message, history)
        self.assertIn(final_failure, history)

    def test_visible_office_and_clarification_messages_are_never_marked(self):
        """确认 Office 操作、澄清问题和用户确认始终保持可见。"""
        thread = self._thread()
        for body, body_json, is_error in (
            ("Please confirm which records.", None, False),
            ("Candidate is ready for confirmation.", None, False),
            ("Provider failed.", None, True),
            (
                "Executing office",
                {"type": "tool_execution", "tool_name": "office", "status": "requested"},
                False,
            ),
        ):
            message = thread.message_post(
                body=body,
                body_json=body_json,
                llm_role="assistant" if body_json is None else "tool",
                author_id=False,
                is_error=is_error,
            )
            self.assertFalse(message.llm_silent_retrieval)
