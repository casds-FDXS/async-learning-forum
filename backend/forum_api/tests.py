from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest import mock

from django.test import Client, RequestFactory, TestCase

from . import storage_service
from . import views


class ForumApiSmokeTests(TestCase):
    def setUp(self):
        views.RATE_LIMIT_EVENTS.clear()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_data_file = Path(self.temp_dir.name) / "data.json"
        self.data_file_patcher = mock.patch("forum_api.storage_service.DATA_FILE", self.temp_data_file)
        self.data_file_patcher.start()

        # 初始化一份临时数据文件，避免污染真实数据。
        storage_service.write_data(storage_service._default_data())
        self.client = Client()

    def tearDown(self):
        self.data_file_patcher.stop()
        self.temp_dir.cleanup()

    def test_ping(self):
        resp = self.client.get("/api/ping")
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(payload["success"])
        self.assertEqual(payload["data"]["message"], "pong")

    def test_get_boards(self):
        resp = self.client.get("/api/boards")
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(payload["success"])
        self.assertIsInstance(payload["data"], list)
        self.assertGreaterEqual(len(payload["data"]), 1)

    def test_get_posts_by_board_response_shape(self):
        resp = self.client.get("/api/boards/1/posts")
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(payload["success"])
        self.assertNotIn("board", payload)
        self.assertIsInstance(payload["data"]["board"], dict)
        self.assertIsInstance(payload["data"]["posts"], list)

    def test_create_post_and_comment(self):
        post_resp = self.client.post(
            "/api/posts",
            data=json.dumps(
                {
                    "title": "测试帖子",
                    "author": "测试用户",
                    "boardId": 1,
                    "content": "测试内容",
                }
            ),
            content_type="application/json",
        )
        post_payload = json.loads(post_resp.content)
        self.assertEqual(post_resp.status_code, 201)
        self.assertTrue(post_payload["success"])

        post_id = post_payload["data"]["id"]
        comment_resp = self.client.post(
            f"/api/posts/{post_id}/comments",
            data=json.dumps({"author": "评论者", "content": "评论内容"}),
            content_type="application/json",
        )
        comment_payload = json.loads(comment_resp.content)
        self.assertEqual(comment_resp.status_code, 201)
        self.assertTrue(comment_payload["success"])

    def test_create_post_rejects_too_long_title(self):
        resp = self.client.post(
            "/api/posts",
            data=json.dumps(
                {
                    "title": "测" * 121,
                    "author": "测试用户",
                    "boardId": 1,
                    "content": "测试内容",
                }
            ),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(payload["success"])
        self.assertIn("title 不能超过", payload["message"])

    def test_create_post_rejects_oversized_request_body(self):
        resp = self.client.post(
            "/api/posts",
            data=json.dumps(
                {
                    "title": "测试帖子",
                    "author": "测试用户",
                    "boardId": 1,
                    "content": "测" * 17000,
                }
            ),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("请求体过大", payload["message"])

    @mock.patch("forum_api.views.call_deepseek", return_value="这是AI测试回复")
    def test_generate_ai_success(self, mock_call):
        resp = self.client.post(
            "/api/ai/generate",
            data=json.dumps(
                {
                    "agentType": "expert_evaluator",
                    "postId": 101,
                    "question": "请重点分析这条回复的论证问题",
                    "selectedCommentIds": [201],
                }
            ),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(payload["success"])
        self.assertTrue(payload["data"]["isAI"])
        self.assertEqual(payload["data"]["agentType"], "expert_evaluator")
        prompt = mock_call.call_args.args[0]
        self.assertIn("请重点分析这条回复的论证问题", prompt)
        self.assertIn("selectedCommentIds: 201", prompt)
        self.assertIn("commentId=201", prompt)

    @mock.patch(
        "forum_api.views.call_deepseek",
        return_value="从学生讨论的视角，我觉得先别急着写结论。可以先补作业题目，再决定哪些资料该留下。",
    )
    def test_generate_ai_filters_meta_speech_sentence(self, _mock_call):
        resp = self.client.post(
            "/api/ai/generate",
            data=json.dumps({"agentType": "student_participant", "postId": 101}),
            content_type="application/json",
        )
        payload = json.loads(resp.content)

        self.assertEqual(resp.status_code, 201)
        self.assertTrue(payload["success"])
        self.assertNotIn("视角", payload["data"]["content"])
        self.assertNotIn("从学生讨论", payload["data"]["content"])
        self.assertIn("可以先补作业题目", payload["data"]["content"])

    def test_generate_ai_selected_comment_ids_must_be_list(self):
        resp = self.client.post(
            "/api/ai/generate",
            data=json.dumps(
                {
                    "agentType": "expert_evaluator",
                    "postId": 101,
                    "selectedCommentIds": "201",
                }
            ),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(payload["success"])
        self.assertIn("selectedCommentIds 必须是数组", payload["message"])

    def test_generate_ai_selected_comment_ids_has_limit(self):
        resp = self.client.post(
            "/api/ai/generate",
            data=json.dumps(
                {
                    "agentType": "expert_evaluator",
                    "postId": 101,
                    "selectedCommentIds": list(range(1, 22)),
                }
            ),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(payload["success"])
        self.assertIn("selectedCommentIds 最多选择", payload["message"])

    def test_generate_ai_question_has_limit(self):
        resp = self.client.post(
            "/api/ai/generate",
            data=json.dumps(
                {
                    "agentType": "expert_evaluator",
                    "postId": 101,
                    "question": "问" * 2001,
                }
            ),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(payload["success"])
        self.assertIn("question 不能超过", payload["message"])

    def test_generate_ai_selected_comment_id_must_exist(self):
        resp = self.client.post(
            "/api/ai/generate",
            data=json.dumps(
                {
                    "agentType": "expert_evaluator",
                    "postId": 101,
                    "selectedCommentIds": [99999],
                }
            ),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(payload["success"])
        self.assertIn("selectedCommentIds 包含不存在的评论 id", payload["message"])

    def test_generate_ai_invalid_agent_type(self):
        resp = self.client.post(
            "/api/ai/generate",
            data=json.dumps({"agentType": "unknown_agent", "postId": 101}),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(payload["success"])
        self.assertIn("不支持的 agentType", payload["message"])

    @mock.patch("forum_api.views.call_deepseek", return_value="旧 summary 已兼容到专家评估")
    def test_legacy_summary_agent_type_is_compatible(self, mock_call):
        resp = self.client.post(
            "/api/ai/generate",
            data=json.dumps({"agentType": "summary", "postId": 101}),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(payload["success"])
        self.assertEqual(payload["data"]["agentType"], "expert_evaluator")
        self.assertIn("专家评估智能体", payload["data"]["author"])
        self.assertIn("专家评估智能体", mock_call.call_args.args[0])

    @mock.patch("forum_api.views.call_deepseek", return_value="这是苏格拉底追问")
    def test_generate_socratic_coach_success(self, mock_call):
        resp = self.client.post(
            "/api/ai/generate",
            data=json.dumps(
                {
                    "agentType": "socratic_coach",
                    "postId": 101,
                    "question": "请帮我打磨：协作学习的关键是观点碰撞",
                    "selectedCommentIds": [201, 202],
                }
            ),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(payload["success"])
        self.assertEqual(payload["data"]["agentType"], "socratic_coach")
        self.assertIn("苏格拉底提问智能体", payload["data"]["author"])

        prompt = mock_call.call_args.args[0]
        self.assertIn("不直接替学生下结论", prompt)
        self.assertIn("协作学习的关键是观点碰撞", prompt)

    @mock.patch("forum_api.views.call_deepseek", return_value="这是只预览不落库的追问")
    def test_preview_ai_does_not_create_comment(self, mock_call):
        before = storage_service.get_post_detail(101)["commentCount"]
        resp = self.client.post(
            "/api/ai/preview",
            data=json.dumps(
                {
                    "agentType": "socratic_coach",
                    "postId": 101,
                    "question": "请继续追问我的想法",
                    "selectedCommentIds": [201],
                }
            ),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        after = storage_service.get_post_detail(101)["commentCount"]

        self.assertEqual(resp.status_code, 200)
        self.assertTrue(payload["success"])
        self.assertEqual(payload["data"]["content"], "这是只预览不落库的追问")
        self.assertEqual(payload["data"]["agentType"], "socratic_coach")
        self.assertEqual(before, after)
        self.assertIn("请继续追问我的想法", mock_call.call_args.args[0])

    def test_legacy_agent_type_mapping(self):
        comment = storage_service.add_ai_comment(
            post_id=101,
            agent_type="guide",
            content="旧类型映射测试",
            author="测试AI",
        )
        self.assertEqual(comment["agentType"], "student_participant")

    def test_comment_mentions_qa_agent_marker(self):
        resp = self.client.post(
            "/api/posts/101/comments",
            data=json.dumps(
                {
                    "author": "测试同学",
                    "content": "@答疑 我不太理解共同认识是如何形成的，可以解释一下吗？",
                }
            ),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(payload["success"])
        self.assertEqual(payload["data"]["mentionAgentType"], "qa_tutor")
        self.assertFalse(payload["data"]["isAI"])

    def test_mock_ai_when_api_key_missing(self):
        with mock.patch.dict("os.environ", {"DEEPSEEK_API_KEY": ""}, clear=False):
            from .ai_service import call_deepseek

            text = call_deepseek("专家评估 当前讨论")
        self.assertIn("模拟 AI 回复", text)

    def test_response_error_shape(self):
        resp = self.client.post(
            "/api/posts",
            data=json.dumps({"title": "缺字段"}),
            content_type="application/json",
        )
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("success", payload)
        self.assertIn("message", payload)
        self.assertFalse(payload["success"])

    def test_debug_admin_is_not_exposed_by_default(self):
        resp = self.client.get("/admin/")
        self.assertEqual(resp.status_code, 404)

    def test_admin_api_requires_token(self):
        with mock.patch.dict("os.environ", {"ADMIN_ACCESS_TOKEN": "test-admin-token"}, clear=False):
            resp = self.client.get("/api/admin/overview")
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 401)
        self.assertFalse(payload["success"])

    def test_admin_api_requires_configured_token(self):
        with mock.patch.dict("os.environ", {"ADMIN_ACCESS_TOKEN": ""}, clear=False):
            resp = self.client.get("/api/admin/overview", HTTP_X_ADMIN_TOKEN="test-admin-token")
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 401)
        self.assertFalse(payload["success"])
        self.assertIn("管理员口令未配置", payload["message"])

    def test_admin_cors_preflight_allows_admin_token_header(self):
        resp = self.client.options(
            "/api/admin/overview",
            HTTP_ORIGIN="http://127.0.0.1:5500",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="x-admin-token",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("x-admin-token", resp["Access-Control-Allow-Headers"].lower())

    def test_cors_does_not_allow_an_untrusted_origin(self):
        resp = self.client.options(
            "/api/boards",
            HTTP_ORIGIN="https://untrusted.example",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
        )
        self.assertNotEqual(resp.get("Access-Control-Allow-Origin"), "*")
        self.assertNotEqual(resp.get("Access-Control-Allow-Origin"), "https://untrusted.example")

    def test_rate_limiter_rejects_a_burst(self):
        request = RequestFactory().post("/api/posts")
        views._enforce_rate_limit(request, "test", 2, 60)
        views._enforce_rate_limit(request, "test", 2, 60)
        with self.assertRaises(PermissionError):
            views._enforce_rate_limit(request, "test", 2, 60)

    def test_rate_limiter_separates_clients_forwarded_by_local_proxy(self):
        factory = RequestFactory()
        first_client = factory.post(
            "/api/posts",
            REMOTE_ADDR="127.0.0.1",
            HTTP_X_FORWARDED_FOR="192.0.2.10",
        )
        second_client = factory.post(
            "/api/posts",
            REMOTE_ADDR="127.0.0.1",
            HTTP_X_FORWARDED_FOR="192.0.2.11",
        )
        views._enforce_rate_limit(first_client, "test", 1, 60)
        views._enforce_rate_limit(second_client, "test", 1, 60)
        with self.assertRaises(PermissionError):
            views._enforce_rate_limit(first_client, "test", 1, 60)

    def test_invalid_admin_requests_do_not_consume_admin_quota(self):
        with mock.patch.dict("os.environ", {"ADMIN_ACCESS_TOKEN": "test-admin-token"}, clear=False):
            unauthorized = self.client.get("/api/admin/overview")
            authorized = self.client.get("/api/admin/overview", HTTP_X_ADMIN_TOKEN="test-admin-token")
        self.assertEqual(unauthorized.status_code, 401)
        self.assertEqual(authorized.status_code, 200)

    def test_security_middleware_sets_referrer_policy(self):
        resp = self.client.get("/api/ping")
        self.assertEqual(resp["Referrer-Policy"], "same-origin")

    def test_admin_overview_with_token(self):
        with mock.patch.dict("os.environ", {"ADMIN_ACCESS_TOKEN": "test-admin-token"}, clear=False):
            resp = self.client.get("/api/admin/overview", HTTP_X_ADMIN_TOKEN="test-admin-token")
        payload = json.loads(resp.content)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(payload["success"])
        self.assertGreaterEqual(payload["data"]["userCount"], 1)

    def test_admin_block_user_rejects_future_comment(self):
        with mock.patch.dict("os.environ", {"ADMIN_ACCESS_TOKEN": "test-admin-token"}, clear=False):
            block_resp = self.client.post(
                "/api/admin/users/block",
                data=json.dumps({"author": "学生B", "blocked": True}),
                content_type="application/json",
                HTTP_X_ADMIN_TOKEN="test-admin-token",
            )
        self.assertEqual(block_resp.status_code, 200)

        comment_resp = self.client.post(
            "/api/posts/101/comments",
            data=json.dumps({"author": "学生B", "content": "我想继续回复"}),
            content_type="application/json",
        )
        payload = json.loads(comment_resp.content)
        self.assertEqual(comment_resp.status_code, 400)
        self.assertFalse(payload["success"])
        self.assertIn("限制发言", payload["message"])

    def test_admin_hide_comment_removes_it_from_public_detail(self):
        with mock.patch.dict("os.environ", {"ADMIN_ACCESS_TOKEN": "test-admin-token"}, clear=False):
            hide_resp = self.client.post(
                "/api/admin/comments/201/hide",
                data=json.dumps({"hidden": True}),
                content_type="application/json",
                HTTP_X_ADMIN_TOKEN="test-admin-token",
            )
        self.assertEqual(hide_resp.status_code, 200)

        detail_resp = self.client.get("/api/posts/101")
        detail_payload = json.loads(detail_resp.content)
        comment_ids = [item["id"] for item in detail_payload["data"]["comments"]]
        self.assertNotIn(201, comment_ids)

        with mock.patch.dict("os.environ", {"ADMIN_ACCESS_TOKEN": "test-admin-token"}, clear=False):
            records_resp = self.client.get("/api/admin/records", HTTP_X_ADMIN_TOKEN="test-admin-token")
        records_payload = json.loads(records_resp.content)
        hidden_record = next(item for item in records_payload["data"] if item["recordType"] == "comment" and item["id"] == 201)
        self.assertTrue(hidden_record["hidden"])

    def test_admin_hide_post_removes_it_from_public_lists(self):
        with mock.patch.dict("os.environ", {"ADMIN_ACCESS_TOKEN": "test-admin-token"}, clear=False):
            hide_resp = self.client.post(
                "/api/admin/posts/101/hide",
                data=json.dumps({"hidden": True}),
                content_type="application/json",
                HTTP_X_ADMIN_TOKEN="test-admin-token",
            )
        self.assertEqual(hide_resp.status_code, 200)

        detail_resp = self.client.get("/api/posts/101")
        self.assertEqual(detail_resp.status_code, 404)

        board_resp = self.client.get("/api/boards/1/posts")
        board_payload = json.loads(board_resp.content)
        post_ids = [item["id"] for item in board_payload["data"]["posts"]]
        self.assertNotIn(101, post_ids)
