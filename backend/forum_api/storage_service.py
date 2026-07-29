from __future__ import annotations

import json
import os
import shutil
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "data.json"
TIME_FORMAT = "%Y-%m-%d %H:%M"
DATA_LOCK = threading.RLock()

LEGACY_AGENT_TYPE_MAP = {
    "guide": "student_participant",
    "summary": "expert_evaluator",
    "finalize": "expert_evaluator",
}

MAX_TITLE_LENGTH = 120
MAX_AUTHOR_LENGTH = 40
MAX_POST_CONTENT_LENGTH = 5000
MAX_COMMENT_CONTENT_LENGTH = 3000


class StorageValidationError(Exception):
    pass


class StorageNotFoundError(Exception):
    pass


class StorageDataError(Exception):
    pass


def _validate_max_length(value: str, field_name: str, max_length: int) -> None:
    if len(value) > max_length:
        raise StorageValidationError(f"{field_name} 不能超过 {max_length} 个字符")


def _now_str() -> str:
    return datetime.now().strftime(TIME_FORMAT)


def _timestamp_str() -> str:
    return datetime.now().strftime("%Y%m%d%H%M%S")


def _default_data() -> dict[str, Any]:
    return {
        "moderation": {
            "blockedAuthors": [],
        },
        "boards": [
            {
                "id": 1,
                "name": "课程讨论区",
                "description": "围绕课程学习问题开展延时讨论",
                "icon": "📎",
            },
            {
                "id": 2,
                "name": "资料分享区",
                "description": "分享学习资料、案例、链接与方法",
                "icon": "📚",
            },
            {
                "id": 3,
                "name": "小组协作区",
                "description": "围绕共同任务进行协作与分工复盘",
                "icon": "👥",
            },
            {
                "id": 4,
                "name": "成果沉淀区",
                "description": "沉淀阶段成果、报告与反思",
                "icon": "🧩",
            },
        ],
        "posts": [
            {
                "id": 101,
                "boardId": 1,
                "boardName": "课程讨论区",
                "title": "如何理解协作学习中的知识建构？",
                "author": "学生A",
                "content": "我认为协作学习不是简单分工，而是在讨论中不断交换观点、提出问题与修正理解，从而逐步形成共同认识。",
                "createdAt": "2026-05-19 20:30",
                "updatedAt": "2026-05-19 21:00",
                "comments": [
                    {
                        "id": 201,
                        "author": "学生B",
                        "content": "我同意。小组成员之间的观点碰撞，往往比最后答案更重要。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-05-19 20:40",
                    },
                    {
                        "id": 202,
                        "author": "学生C",
                        "content": "可以再讨论“共同认识”如何形成，比如通过提问、反驳和证据补充。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-05-19 20:45",
                    },
                    {
                        "id": 203,
                        "author": "专家评估智能体（EXPERT）",
                        "content": "当前讨论方向清晰，建议补充具体案例作为证据，让结论更有可验证性。",
                        "isAI": True,
                        "agentType": "expert_evaluator",
                        "createdAt": "2026-05-19 21:00",
                    },
                ],
            },
            {
                "id": 102,
                "boardId": 2,
                "boardName": "资料分享区",
                "title": "请推荐 AI 产品开发的高质量学习资料",
                "author": "学生D",
                "content": "我想系统学习 AI 产品开发与提示词工程，最好是有路线、案例和实践模板的资料。",
                "createdAt": "2026-05-20 10:15",
                "updatedAt": "2026-05-20 10:40",
                "comments": [
                    {
                        "id": 204,
                        "author": "学生E",
                        "content": "可以先从官方文档入手，再配合小项目练习，先跑通再优化。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-05-20 10:30",
                    },
                    {
                        "id": 205,
                        "author": "学生F",
                        "content": "建议建立自己的提示词库，每次实验记录输入、输出和改进点。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-05-20 10:40",
                    },
                ],
            },
            {
                "id": 103,
                "boardId": 3,
                "boardName": "小组协作区",
                "title": "小组任务怎么分工才不会失衡？",
                "author": "学生G",
                "content": "我们组里经常出现有人很忙、有人很闲的情况，想讨论更公平且高效的协作方式。",
                "createdAt": "2026-05-21 14:20",
                "updatedAt": "2026-05-21 14:45",
                "comments": [
                    {
                        "id": 206,
                        "author": "学生H",
                        "content": "可以先把任务拆成颗粒度一致的小块，再按能力和时间来匹配。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-05-21 14:35",
                    },
                    {
                        "id": 207,
                        "author": "学生I",
                        "content": "每次站会同步进度并及时调整分工，能减少“隐形负担”。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-05-21 14:45",
                    },
                ],
            },
            {
                "id": 104,
                "boardId": 1,
                "boardName": "课程讨论区",
                "title": "协作学习里“共同认识”是不是等于“少数服从多数”？",
                "author": "学生J",
                "content": "我们组讨论时经常通过投票收敛观点。我有点困惑：这到底是知识建构，还是只是更快地达成一致？",
                "createdAt": "2026-06-01 18:30",
                "updatedAt": "2026-06-01 18:40",
                "comments": [
                    {
                        "id": 208,
                        "author": "学生K",
                        "content": "我觉得投票只是收敛工具，关键是投票前有没有把证据讲清楚。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-06-01 18:35",
                    },
                    {
                        "id": 209,
                        "author": "学生L",
                        "content": "如果只是看谁声音大，那就不是共同认识，最多是临时妥协。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-06-01 18:39",
                    },
                ],
            },
            {
                "id": 105,
                "boardId": 3,
                "boardName": "小组协作区",
                "title": "小组冲突：进度优先还是质量优先？",
                "author": "学生M",
                "content": "我们这周要交阶段成果。有人主张先交一个能跑的版本，有人坚持先打磨逻辑和证据。怎么平衡？",
                "createdAt": "2026-06-01 18:50",
                "updatedAt": "2026-06-01 19:00",
                "comments": [
                    {
                        "id": 210,
                        "author": "学生N",
                        "content": "先可交付再迭代，不然可能两边都做不好。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-06-01 18:54",
                    },
                    {
                        "id": 211,
                        "author": "学生O",
                        "content": "如果质量太差，后面返工更重，进度也未必快。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-06-01 18:57",
                    },
                    {
                        "id": 212,
                        "author": "专家评估智能体（EXPERT）",
                        "content": "建议定义“最低可接受质量线”，先交可运行版本，同时保留一轮证据补强窗口。",
                        "isAI": True,
                        "agentType": "expert_evaluator",
                        "createdAt": "2026-06-01 19:00",
                    },
                ],
            },
            {
                "id": 106,
                "boardId": 2,
                "boardName": "资料分享区",
                "title": "资料很多但观点混乱，怎么快速整理成可用知识？",
                "author": "学生P",
                "content": "我收藏了很多链接和笔记，但写作业时还是不知道怎么组织论点。有没有实操流程？",
                "createdAt": "2026-06-01 19:10",
                "updatedAt": "2026-06-01 19:16",
                "comments": [
                    {
                        "id": 213,
                        "author": "学生Q",
                        "content": "可以先按“概念-证据-案例-反例”做四栏卡片，再组装成提纲。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-06-01 19:13",
                    },
                    {
                        "id": 214,
                        "author": "学生R",
                        "content": "我会先删掉和任务无关的资料，避免信息过载。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-06-01 19:16",
                    },
                ],
            },
            {
                "id": 107,
                "boardId": 4,
                "boardName": "成果沉淀区",
                "title": "阶段复盘：我们讨论很热闹，但最终产出不稳定",
                "author": "学生S",
                "content": "这两周讨论很多，但每次成稿质量波动很大。想找出“讨论热闹但产出不稳”的原因。",
                "createdAt": "2026-06-01 19:25",
                "updatedAt": "2026-06-01 19:34",
                "comments": [
                    {
                        "id": 215,
                        "author": "学生T",
                        "content": "可能是每次分工都临时决定，没有固定的检查节点。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-06-01 19:29",
                    },
                    {
                        "id": 216,
                        "author": "学生U",
                        "content": "还有一个问题是标准不统一，大家对“完成”的定义不同。",
                        "isAI": False,
                        "agentType": "",
                        "createdAt": "2026-06-01 19:31",
                    },
                    {
                        "id": 217,
                        "author": "答疑智能体（Q&A）",
                        "content": "可以先定义统一验收标准，再把每次讨论结论映射到标准清单，减少主观偏差。",
                        "isAI": True,
                        "agentType": "qa_tutor",
                        "createdAt": "2026-06-01 19:34",
                    },
                ],
            },
        ],
    }


def _ensure_data_file() -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        write_data(_default_data())


def _backup_invalid_data_file() -> Path | None:
    if not DATA_FILE.exists():
        return None
    backup_file = DATA_FILE.with_name(f"{DATA_FILE.stem}.invalid.{_timestamp_str()}{DATA_FILE.suffix}")
    try:
        shutil.copy2(DATA_FILE, backup_file)
    except OSError:
        return None
    return backup_file


def _as_int(value: Any, field_name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise StorageValidationError(f"{field_name} 必须是整数") from exc


def _parse_time(value: str) -> datetime:
    try:
        return datetime.strptime(value, TIME_FORMAT)
    except ValueError:
        return datetime.min


def _post_comment_count(post: dict[str, Any]) -> int:
    return len([comment for comment in post.get("comments") or [] if not comment.get("hidden")])


def _post_has_ai_summary(post: dict[str, Any]) -> bool:
    comments = post.get("comments") or []
    return any(bool(comment.get("isAI")) for comment in comments)


def _find_board(data: dict[str, Any], board_id: int) -> dict[str, Any] | None:
    for board in data["boards"]:
        if board.get("id") == board_id:
            return board
    return None


def _find_post(data: dict[str, Any], post_id: int) -> dict[str, Any] | None:
    for post in data["posts"]:
        if post.get("id") == post_id:
            return post
    return None


def _next_post_id(data: dict[str, Any]) -> int:
    max_id = max((post.get("id", 100) for post in data["posts"]), default=100)
    return max_id + 1


def _next_comment_id(data: dict[str, Any]) -> int:
    all_comment_ids: list[int] = []
    for post in data["posts"]:
        for comment in post.get("comments") or []:
            if isinstance(comment.get("id"), int):
                all_comment_ids.append(comment["id"])
    return (max(all_comment_ids) if all_comment_ids else 200) + 1


def _normalize_comment(comment: dict[str, Any]) -> bool:
    changed = False

    if "isAI" not in comment:
        comment["isAI"] = False
        changed = True
    else:
        is_ai = bool(comment["isAI"])
        if comment["isAI"] != is_ai:
            comment["isAI"] = is_ai
            changed = True

    current_agent_type = str(comment.get("agentType", "")).strip()
    mapped_agent_type = LEGACY_AGENT_TYPE_MAP.get(current_agent_type, current_agent_type)
    if current_agent_type != mapped_agent_type:
        comment["agentType"] = mapped_agent_type
        changed = True
    elif "agentType" not in comment:
        comment["agentType"] = ""
        changed = True

    if "hidden" not in comment:
        comment["hidden"] = False
        changed = True

    return changed


def _normalize_data(data: dict[str, Any]) -> bool:
    changed = False

    boards = data.get("boards")
    posts = data.get("posts")
    if not isinstance(boards, list) or not isinstance(posts, list):
        raise StorageDataError("data.json 缺少 boards 或 posts 列表字段")

    moderation = data.get("moderation")
    if not isinstance(moderation, dict):
        data["moderation"] = {"blockedAuthors": []}
        moderation = data["moderation"]
        changed = True
    if not isinstance(moderation.get("blockedAuthors"), list):
        moderation["blockedAuthors"] = []
        changed = True

    board_name_map: dict[int, str] = {}
    for board in boards:
        if not isinstance(board, dict):
            continue
        bid = board.get("id")
        if isinstance(bid, int):
            board_name_map[bid] = str(board.get("name", "")).strip()

    for post in posts:
        if not isinstance(post, dict):
            continue

        if "hidden" not in post:
            post["hidden"] = False
            changed = True

        comments = post.get("comments")
        if not isinstance(comments, list):
            post["comments"] = []
            comments = post["comments"]
            changed = True

        board_id = post.get("boardId")
        expected_board_name = board_name_map.get(board_id, "")
        current_board_name = str(post.get("boardName", "")).strip()
        if expected_board_name and current_board_name != expected_board_name:
            post["boardName"] = expected_board_name
            changed = True

        if "updatedAt" not in post or not str(post.get("updatedAt", "")).strip():
            post["updatedAt"] = str(post.get("createdAt", "")).strip() or _now_str()
            changed = True

        for comment in comments:
            if isinstance(comment, dict) and _normalize_comment(comment):
                changed = True

    return changed


def _summarize_post(post: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": post["id"],
        "title": post["title"],
        "author": post["author"],
        "boardId": post["boardId"],
        "boardName": post["boardName"],
        "content": post["content"],
        "createdAt": post["createdAt"],
        "commentCount": _post_comment_count(post),
        "hasAiSummary": _post_has_ai_summary(post),
    }


def read_data() -> dict[str, Any]:
    with DATA_LOCK:
        _ensure_data_file()
        try:
            content = DATA_FILE.read_text(encoding="utf-8")
            if not content.strip():
                _backup_invalid_data_file()
                data = _default_data()
                write_data(data)
                return data
            data = json.loads(content)
        except json.JSONDecodeError:
            _backup_invalid_data_file()
            data = _default_data()
            write_data(data)
        except OSError as exc:
            raise StorageDataError(f"读取数据文件失败: {exc}") from exc

        if not isinstance(data, dict):
            raise StorageDataError("data.json 数据格式错误，应为 JSON 对象")

        normalized = _normalize_data(data)
        if normalized:
            write_data(data)

        return data


def write_data(data: dict[str, Any]) -> None:
    with DATA_LOCK:
        try:
            DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
            temp_file = DATA_FILE.with_name(f"{DATA_FILE.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp")
            temp_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            temp_file.replace(DATA_FILE)
        except OSError as exc:
            raise StorageDataError(f"写入数据文件失败: {exc}") from exc


def get_boards() -> list[dict[str, Any]]:
    data = read_data()
    post_counts: dict[int, int] = {}
    comment_counts: dict[int, int] = {}
    for post in data["posts"]:
        if post.get("hidden"):
            continue
        board_id = post.get("boardId")
        post_counts[board_id] = post_counts.get(board_id, 0) + 1
        comment_counts[board_id] = comment_counts.get(board_id, 0) + _post_comment_count(post)

    boards = []
    for board in data["boards"]:
        boards.append(
            {
                **board,
                "postCount": post_counts.get(board["id"], 0),
                "commentCount": comment_counts.get(board["id"], 0),
            }
        )
    return boards


def get_latest_posts(limit: int = 20) -> list[dict[str, Any]]:
    data = read_data()
    posts = sorted(
        [post for post in data["posts"] if not post.get("hidden")],
        key=lambda post: _parse_time(post.get("createdAt", "")),
        reverse=True,
    )
    return [_summarize_post(post) for post in posts[:limit]]


def get_posts_by_board(board_id: Any) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    bid = _as_int(board_id, "boardId")
    data = read_data()
    board = _find_board(data, bid)
    if board is None:
        raise StorageNotFoundError("boardId 不存在")

    posts = [post for post in data["posts"] if post.get("boardId") == bid and not post.get("hidden")]
    posts.sort(key=lambda post: _parse_time(post.get("createdAt", "")), reverse=True)
    return board, [_summarize_post(post) for post in posts]


def get_post_detail(post_id: Any) -> dict[str, Any]:
    pid = _as_int(post_id, "postId")
    data = read_data()
    post = _find_post(data, pid)
    if post is None or post.get("hidden"):
        raise StorageNotFoundError("postId 不存在")

    comments = sorted(
        [comment for comment in post.get("comments") or [] if not comment.get("hidden")],
        key=lambda comment: _parse_time(str(comment.get("createdAt", ""))),
    )
    return {
        "id": post["id"],
        "title": post["title"],
        "author": post["author"],
        "boardId": post["boardId"],
        "boardName": post["boardName"],
        "content": post["content"],
        "createdAt": post["createdAt"],
        "updatedAt": post.get("updatedAt", post["createdAt"]),
        "comments": comments,
        "commentCount": len(comments),
        "hasAiSummary": _post_has_ai_summary(post),
    }


def create_post(post_data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(post_data, dict):
        raise StorageValidationError("请求体必须是 JSON 对象")

    required_fields = ["title", "author", "boardId", "content"]
    for field in required_fields:
        if not str(post_data.get(field, "")).strip():
            raise StorageValidationError(f"缺少必要字段: {field}")

    board_id = _as_int(post_data.get("boardId"), "boardId")
    title = str(post_data["title"]).strip()
    author = str(post_data["author"]).strip()
    content = str(post_data["content"]).strip()
    _validate_max_length(title, "title", MAX_TITLE_LENGTH)
    _validate_max_length(author, "author", MAX_AUTHOR_LENGTH)
    _validate_max_length(content, "content", MAX_POST_CONTENT_LENGTH)

    with DATA_LOCK:
        data = read_data()
        if author in set(data.get("moderation", {}).get("blockedAuthors", [])):
            raise StorageValidationError("该昵称已被管理员限制发言")
        board = _find_board(data, board_id)
        if board is None:
            raise StorageNotFoundError("boardId 不存在")

        now = _now_str()
        post = {
            "id": _next_post_id(data),
            "boardId": board_id,
            "boardName": board["name"],
            "title": title,
            "author": author,
            "content": content,
            "createdAt": now,
            "updatedAt": now,
            "comments": [],
        }

        data["posts"].append(post)
        write_data(data)
        return post


def create_comment(post_id: Any, comment_data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(comment_data, dict):
        raise StorageValidationError("请求体必须是 JSON 对象")

    author = str(comment_data.get("author", "")).strip()
    content = str(comment_data.get("content", "")).strip()
    if not author:
        raise StorageValidationError("缺少必要字段: author")
    if not content:
        raise StorageValidationError("缺少必要字段: content")
    _validate_max_length(author, "author", MAX_AUTHOR_LENGTH)
    _validate_max_length(content, "content", MAX_COMMENT_CONTENT_LENGTH)

    pid = _as_int(post_id, "postId")
    with DATA_LOCK:
        data = read_data()
        if author in set(data.get("moderation", {}).get("blockedAuthors", [])):
            raise StorageValidationError("该昵称已被管理员限制发言")
        post = _find_post(data, pid)
        if post is None or post.get("hidden"):
            raise StorageNotFoundError("postId 不存在")

        comment = {
            "id": _next_comment_id(data),
            "author": author,
            "content": content,
            "isAI": False,
            "agentType": "",
            "hidden": False,
            "createdAt": _now_str(),
        }

        post.setdefault("comments", []).append(comment)
        post["updatedAt"] = _now_str()
        write_data(data)
        return comment


def add_ai_comment(post_id: Any, agent_type: str, content: str, author: str) -> dict[str, Any]:
    if not content.strip():
        raise StorageValidationError("AI 返回内容为空")

    pid = _as_int(post_id, "postId")
    with DATA_LOCK:
        data = read_data()
        post = _find_post(data, pid)
        if post is None or post.get("hidden"):
            raise StorageNotFoundError("postId 不存在")

        normalized_agent_type = LEGACY_AGENT_TYPE_MAP.get(agent_type, agent_type)
        comment = {
            "id": _next_comment_id(data),
            "author": author,
            "content": content.strip(),
            "isAI": True,
            "agentType": normalized_agent_type,
            "hidden": False,
            "createdAt": _now_str(),
        }

        post.setdefault("comments", []).append(comment)
        post["updatedAt"] = _now_str()
        write_data(data)
        return comment


def get_admin_overview() -> dict[str, Any]:
    data = read_data()
    posts = data["posts"]
    comments = [comment for post in posts for comment in post.get("comments") or []]
    visible_posts = [post for post in posts if not post.get("hidden")]
    visible_comments = [comment for comment in comments if not comment.get("hidden")]
    authors = _collect_admin_users(data)
    return {
        "boardCount": len(data["boards"]),
        "postCount": len(visible_posts),
        "hiddenPostCount": len(posts) - len(visible_posts),
        "commentCount": len(visible_comments),
        "hiddenCommentCount": len(comments) - len(visible_comments),
        "aiCommentCount": len([comment for comment in visible_comments if comment.get("isAI")]),
        "userCount": len(authors),
        "blockedUserCount": len(data.get("moderation", {}).get("blockedAuthors", [])),
    }


def _collect_admin_users(data: dict[str, Any]) -> list[dict[str, Any]]:
    users: dict[str, dict[str, Any]] = {}
    blocked = set(data.get("moderation", {}).get("blockedAuthors", []))

    def touch_user(author: str, created_at: str, kind: str, hidden: bool) -> None:
        name = author.strip() or "匿名"
        user = users.setdefault(
            name,
            {
                "name": name,
                "postCount": 0,
                "commentCount": 0,
                "hiddenRecordCount": 0,
                "latestAt": "",
                "blocked": name in blocked,
            },
        )
        if kind == "post":
            user["postCount"] += 1
        if kind == "comment":
            user["commentCount"] += 1
        if hidden:
            user["hiddenRecordCount"] += 1
        if created_at and _parse_time(created_at) >= _parse_time(user["latestAt"]):
            user["latestAt"] = created_at

    for post in data["posts"]:
        touch_user(str(post.get("author", "")), str(post.get("createdAt", "")), "post", bool(post.get("hidden")))
        for comment in post.get("comments") or []:
            touch_user(
                str(comment.get("author", "")),
                str(comment.get("createdAt", "")),
                "comment",
                bool(comment.get("hidden")),
            )

    return sorted(users.values(), key=lambda item: _parse_time(item["latestAt"]), reverse=True)


def get_admin_users() -> list[dict[str, Any]]:
    data = read_data()
    return _collect_admin_users(data)


def get_admin_records() -> list[dict[str, Any]]:
    data = read_data()
    records: list[dict[str, Any]] = []
    for post in data["posts"]:
        records.append(
            {
                "recordType": "post",
                "id": post["id"],
                "postId": post["id"],
                "boardId": post.get("boardId"),
                "boardName": post.get("boardName"),
                "title": post.get("title"),
                "author": post.get("author"),
                "content": post.get("content"),
                "createdAt": post.get("createdAt"),
                "hidden": bool(post.get("hidden")),
                "isAI": False,
                "agentType": "",
            }
        )
        for comment in post.get("comments") or []:
            records.append(
                {
                    "recordType": "comment",
                    "id": comment["id"],
                    "postId": post["id"],
                    "boardId": post.get("boardId"),
                    "boardName": post.get("boardName"),
                    "title": post.get("title"),
                    "author": comment.get("author"),
                    "content": comment.get("content"),
                    "createdAt": comment.get("createdAt"),
                    "hidden": bool(comment.get("hidden")),
                    "isAI": bool(comment.get("isAI")),
                    "agentType": comment.get("agentType", ""),
                }
            )
    records.sort(key=lambda item: _parse_time(str(item.get("createdAt", ""))), reverse=True)
    return records


def set_author_blocked(author: str, blocked: bool) -> dict[str, Any]:
    author_name = str(author or "").strip()
    if not author_name:
        raise StorageValidationError("缺少必要字段: author")

    with DATA_LOCK:
        data = read_data()
        blocked_authors = data.setdefault("moderation", {}).setdefault("blockedAuthors", [])
        if blocked and author_name not in blocked_authors:
            blocked_authors.append(author_name)
        if not blocked and author_name in blocked_authors:
            blocked_authors.remove(author_name)
        write_data(data)
        user = next((item for item in _collect_admin_users(data) if item["name"] == author_name), None)
        return user or {"name": author_name, "blocked": blocked, "postCount": 0, "commentCount": 0}


def set_post_hidden(post_id: Any, hidden: bool) -> dict[str, Any]:
    pid = _as_int(post_id, "postId")
    with DATA_LOCK:
        data = read_data()
        post = _find_post(data, pid)
        if post is None:
            raise StorageNotFoundError("postId 不存在")
        post["hidden"] = bool(hidden)
        post["updatedAt"] = _now_str()
        write_data(data)
        return {"recordType": "post", "id": pid, "hidden": bool(hidden)}


def set_comment_hidden(comment_id: Any, hidden: bool) -> dict[str, Any]:
    cid = _as_int(comment_id, "commentId")
    with DATA_LOCK:
        data = read_data()
        for post in data["posts"]:
            for comment in post.get("comments") or []:
                if comment.get("id") == cid:
                    comment["hidden"] = bool(hidden)
                    post["updatedAt"] = _now_str()
                    write_data(data)
                    return {"recordType": "comment", "id": cid, "postId": post["id"], "hidden": bool(hidden)}
        raise StorageNotFoundError("commentId 不存在")
