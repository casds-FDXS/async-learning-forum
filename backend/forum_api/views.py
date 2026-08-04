from __future__ import annotations

import json
import hmac
import os
import re
import threading
import time
from collections import defaultdict, deque
from typing import Callable

from django.http import HttpRequest
from django.views.decorators.csrf import csrf_exempt

from .ai_service import AIServiceError, call_deepseek
from .prompt_service import build_prompt, get_agent_name, normalize_agent_type
from .response_utils import error, success
from .storage_service import (
    StorageDataError,
    StorageNotFoundError,
    StorageValidationError,
    add_ai_comment,
    create_comment,
    create_post,
    get_admin_overview,
    get_admin_records,
    get_admin_users,
    get_boards,
    get_latest_posts,
    get_post_detail,
    get_posts_by_board,
    set_author_blocked,
    set_comment_hidden,
    set_post_hidden,
)


MENTION_AGENT_MAP = (
    ("student_participant", ("@学生", "@学生智能体", "@student")),
    ("expert_evaluator", ("@专家", "@专家智能体", "@expert")),
    ("qa_tutor", ("@答疑", "@答疑智能体", "@助教", "@qa", "@q&a")),
)
MAX_SELECTED_COMMENT_IDS = 20
MAX_AI_QUESTION_LENGTH = 2000
MAX_REQUEST_BODY_BYTES = int(os.getenv("MAX_REQUEST_BODY_BYTES", "16384"))
RATE_LIMIT_LOCK = threading.RLock()
RATE_LIMIT_EVENTS: dict[tuple[str, str], deque[float]] = defaultdict(deque)
TRUSTED_PROXY_IPS = {
    address.strip()
    for address in os.getenv("TRUSTED_PROXY_IPS", "127.0.0.1,::1").split(",")
    if address.strip()
}
AI_META_SPEECH_PATTERN = re.compile(
    r"(从[^。！？!?；;\n]{0,50}(?:角度|视角|立场)"
    r"|站在[^。！？!?；;\n]{0,50}(?:角度|视角|立场)"
    r"|作为[^。！？!?；;\n]{0,50}(?:智能体|学生|专家|助教|老师|导师|教练)"
    r"|我(?:会|将)?(?:从|以)[^。！？!?；;\n]{0,50}(?:角度|视角|立场)"
    r"|我(?:会|将)?扮演"
    r"|角度[一二三四五六七八九十\d]+[：:])"
)
SENTENCE_PATTERN = re.compile(r"[^。！？!?；;]+[。！？!?；;]?\s*")


def _detect_mention_agent(content: str) -> str:
    lowered = content.lower()
    # 演示版只处理第一处命中的 @ 智能体，避免同一条评论重复触发多次生成。
    for agent_type, aliases in MENTION_AGENT_MAP:
        if any(alias.lower() in lowered for alias in aliases):
            return agent_type
    return ""


def _read_int_list(value, field_name: str) -> list[int]:
    if value in (None, ""):
        return []
    if not isinstance(value, list):
        raise StorageValidationError(f"{field_name} 必须是数组")

    result: list[int] = []
    for item in value:
        try:
            parsed = int(item)
        except (TypeError, ValueError) as exc:
            raise StorageValidationError(f"{field_name} 必须只包含整数") from exc
        if parsed not in result:
            result.append(parsed)
    if len(result) > MAX_SELECTED_COMMENT_IDS:
        raise StorageValidationError(f"{field_name} 最多选择 {MAX_SELECTED_COMMENT_IDS} 条评论")
    return result


def _read_json_body(request: HttpRequest) -> dict:
    if len(request.body) > MAX_REQUEST_BODY_BYTES:
        raise StorageValidationError("请求体过大")
    if not request.body:
        return {}
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise StorageValidationError("JSON 格式错误") from exc
    if not isinstance(payload, dict):
        raise StorageValidationError("请求体必须是 JSON 对象")
    return payload


def _enforce_rate_limit(request: HttpRequest, bucket: str, limit: int, window_seconds: int) -> None:
    """Apply a small in-memory guard for the demo's anonymous write endpoints."""
    client_ip = request.META.get("REMOTE_ADDR", "unknown")
    forwarded_for = request.headers.get("X-Forwarded-For", "")
    if client_ip in TRUSTED_PROXY_IPS and forwarded_for:
        client_ip = forwarded_for.split(",", 1)[0].strip() or client_ip
    now = time.monotonic()
    key = (bucket, client_ip)
    with RATE_LIMIT_LOCK:
        events = RATE_LIMIT_EVENTS[key]
        while events and now - events[0] >= window_seconds:
            events.popleft()
        if len(events) >= limit:
            raise PermissionError("请求过于频繁，请稍后再试")
        events.append(now)


def _get_admin_token() -> str:
    return os.getenv("ADMIN_ACCESS_TOKEN", "").strip()


def _validate_admin_token(request: HttpRequest) -> None:
    expected_token = _get_admin_token()
    provided_token = request.headers.get("X-Admin-Token", "").strip()
    if not expected_token:
        raise PermissionError("管理员口令未配置，请在 backend/.env 中设置 ADMIN_ACCESS_TOKEN")
    if not expected_token or not provided_token or not hmac.compare_digest(provided_token, expected_token):
        raise PermissionError("管理员口令错误或缺失")


def api_view(
    methods: list[str],
    rate_limit: tuple[str, int, int] | None = None,
) -> Callable:
    def decorator(func: Callable) -> Callable:
        @csrf_exempt
        def wrapper(request: HttpRequest, *args, **kwargs):
            if request.method == "OPTIONS":
                return success({})
            if request.method not in methods:
                return error("请求方法错误", status=405)
            try:
                if rate_limit is not None:
                    _enforce_rate_limit(request, *rate_limit)
                return func(request, *args, **kwargs)
            except StorageValidationError as exc:
                return error(str(exc), status=400)
            except StorageNotFoundError as exc:
                return error(str(exc), status=404)
            except AIServiceError as exc:
                return error(str(exc), status=500)
            except StorageDataError as exc:
                return error(str(exc), status=500)
            except ValueError as exc:
                return error(str(exc), status=400)
            except PermissionError as exc:
                return error(str(exc), status=401)
            except Exception as exc:  # noqa: BLE001
                return error("服务器内部错误，请稍后重试", status=500)

        return wrapper

    return decorator


def admin_api_view(methods: list[str]) -> Callable:
    def decorator(func: Callable) -> Callable:
        @api_view(methods)
        def wrapper(request: HttpRequest, *args, **kwargs):
            _validate_admin_token(request)
            _enforce_rate_limit(request, "admin", 60, 600)
            return func(request, *args, **kwargs)

        return wrapper

    return decorator


@api_view(["GET"])
def ping(_request: HttpRequest):
    return success({"message": "pong"})


@api_view(["GET"])
def api_index(_request: HttpRequest):
    return success(
        {
            "name": "AI Forum API",
            "availableEndpoints": [
                "GET /api/boards",
                "GET /api/posts/latest",
                "GET /api/boards/<board_id>/posts",
                "GET /api/posts/<post_id>",
                "POST /api/posts",
                "POST /api/posts/<post_id>/comments",
                "POST /api/ai/generate",
                "POST /api/ai/preview",
                "GET /api/admin/overview",
                "GET /api/admin/users",
                "GET /api/admin/records",
            ],
        }
    )


@api_view(["GET"])
def get_boards_view(_request: HttpRequest):
    boards = get_boards()
    return success(boards)


@api_view(["GET"])
def get_latest_posts_view(request: HttpRequest):
    limit = request.GET.get("limit", "20")
    try:
        limit_num = int(limit)
    except ValueError as exc:
        raise StorageValidationError("limit 必须是整数") from exc
    posts = get_latest_posts(limit=max(1, min(limit_num, 100)))
    return success(posts)


@api_view(["GET"])
def get_posts_by_board_view(_request: HttpRequest, board_id: int):
    board, posts = get_posts_by_board(board_id)
    return success({"board": board, "posts": posts})


@api_view(["GET"])
def get_post_detail_view(_request: HttpRequest, post_id: int):
    post = get_post_detail(post_id)
    return success(post)


@api_view(["POST"], rate_limit=("write", 30, 600))
def create_post_view(request: HttpRequest):
    payload = _read_json_body(request)
    new_post = create_post(payload)
    return success({"id": new_post["id"]}, status=201)


@api_view(["POST"], rate_limit=("write", 30, 600))
def create_comment_view(request: HttpRequest, post_id: int):
    payload = _read_json_body(request)
    comment = create_comment(post_id, payload)
    # 后端只负责识别 @ 智能体并返回标记；前端再调用 /api/ai/generate，避免普通评论接口阻塞或重复落库。
    return success({**comment, "mentionAgentType": _detect_mention_agent(comment["content"])}, status=201)


def _validate_selected_comment_ids(post: dict, selected_comment_ids: list[int]) -> None:
    if not selected_comment_ids:
        return
    existing_ids = {int(comment["id"]) for comment in post.get("comments", []) if "id" in comment}
    missing_ids = [cid for cid in selected_comment_ids if cid not in existing_ids]
    if missing_ids:
        missing_text = ", ".join(str(cid) for cid in missing_ids)
        raise StorageValidationError(f"selectedCommentIds 包含不存在的评论 id: {missing_text}")


def _sanitize_ai_text(content: str) -> str:
    cleaned_lines: list[str] = []
    for line in str(content or "").splitlines():
        kept_sentences = [
            sentence.strip()
            for sentence in SENTENCE_PATTERN.findall(line)
            if not AI_META_SPEECH_PATTERN.search(sentence)
        ]
        cleaned_line = "".join(kept_sentences).strip()
        if cleaned_line:
            cleaned_lines.append(cleaned_line)
    cleaned = "\n".join(cleaned_lines).strip()
    return cleaned or "这条回复包含不适合展示的角色声明，已被屏蔽。请重新生成一次。"


def _build_ai_result(payload: dict) -> dict:
    agent_type = normalize_agent_type(str(payload.get("agentType", "")).strip())
    post_id = payload.get("postId")
    question = str(payload.get("question", "")).strip()
    selected_comment_ids = _read_int_list(payload.get("selectedCommentIds"), "selectedCommentIds")

    if not agent_type:
        raise StorageValidationError("缺少必要字段: agentType")
    if post_id is None:
        raise StorageValidationError("缺少必要字段: postId")
    if len(question) > MAX_AI_QUESTION_LENGTH:
        raise StorageValidationError(f"question 不能超过 {MAX_AI_QUESTION_LENGTH} 个字符")

    post = get_post_detail(post_id)
    _validate_selected_comment_ids(post, selected_comment_ids)
    prompt = build_prompt(
        agent_type,
        post,
        question=question,
        selected_comment_ids=selected_comment_ids,
    )
    ai_text = _sanitize_ai_text(call_deepseek(prompt))
    author = get_agent_name(agent_type)
    return {
        "agentType": agent_type,
        "author": author,
        "content": ai_text,
        "postId": int(post_id),
    }


@api_view(["POST"], rate_limit=("ai", 12, 600))
def generate_ai_view(request: HttpRequest):
    payload = _read_json_body(request)
    result = _build_ai_result(payload)
    ai_comment = add_ai_comment(
        result["postId"],
        result["agentType"],
        result["content"],
        result["author"],
    )
    return success(ai_comment, status=201)


@api_view(["POST"], rate_limit=("ai", 12, 600))
def preview_ai_view(request: HttpRequest):
    payload = _read_json_body(request)
    result = _build_ai_result(payload)
    return success(result)


@admin_api_view(["GET"])
def admin_overview_view(_request: HttpRequest):
    return success(get_admin_overview())


@admin_api_view(["GET"])
def admin_users_view(_request: HttpRequest):
    return success(get_admin_users())


@admin_api_view(["GET"])
def admin_records_view(_request: HttpRequest):
    return success(get_admin_records())


@admin_api_view(["POST"])
def admin_block_user_view(request: HttpRequest):
    payload = _read_json_body(request)
    author = payload.get("author", "")
    blocked = bool(payload.get("blocked", True))
    return success(set_author_blocked(author, blocked))


@admin_api_view(["POST"])
def admin_hide_post_view(request: HttpRequest, post_id: int):
    payload = _read_json_body(request)
    hidden = bool(payload.get("hidden", True))
    return success(set_post_hidden(post_id, hidden))


@admin_api_view(["POST"])
def admin_hide_comment_view(request: HttpRequest, comment_id: int):
    payload = _read_json_body(request)
    hidden = bool(payload.get("hidden", True))
    return success(set_comment_hidden(comment_id, hidden))
