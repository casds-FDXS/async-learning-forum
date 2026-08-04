from __future__ import annotations

import json
import os
import threading
import time
from typing import Any
from urllib import error, request


class AIServiceError(Exception):
    pass


AI_CALL_LOCK = threading.Lock()
LAST_AI_CALL_AT = 0.0


def _mock_ai_response(prompt: str, reason: str = "当前未配置 DeepSeek API Key") -> str:
    lower_prompt = prompt.lower()
    if "socratic" in lower_prompt or "苏格拉底" in prompt:
        return (
            f"【模拟 AI 回复：{reason}】\n"
            "我先帮你把想法收束一下：你正在关注协作学习中“观点碰撞”如何推动理解变化。"
            "可以继续想三个问题：观点碰撞具体发生在什么环节？什么证据能说明它带来了理解改进？"
            "如果没有共同记录或反思，碰撞会不会只停留在争论？下一步可以先补一个课堂或小组讨论案例。"
        )
    if "专家评估" in prompt:
        return (
            f"【模拟 AI 回复：{reason}】\n"
            "这段讨论的方向是对的，已经抓住了协作学习里的互动和共同理解。"
            "现在最弱的是证据：大家提到了观点碰撞、提问和补充材料，但还没说清这些动作怎样让认识发生变化。"
            "建议补一个真实小组讨论案例，把“分歧、协商、修正、达成共识”的过程写出来。"
        )
    if "答疑" in prompt or "Q&A" in prompt:
        return (
            f"【模拟 AI 回复：{reason}】\n"
            "你想弄清楚“共同认识”到底怎么形成。"
            "可以把它理解成一个逐步对齐的过程：先有人说出不同看法，接着通过追问和证据补充把分歧暴露出来，然后大家调整原来的理解，最后形成一个都能接受的解释。"
            "你可以找一段真实讨论，标出哪一句话让观点发生了变化。"
        )
    return (
        f"【模拟 AI 回复：{reason}】\n"
        "我觉得这里可以继续追问一下：大家说的“观点碰撞”是不是只代表意见不同，还是还包括拿证据互相修正？"
        "如果能举一个小组讨论里观点被改变的例子，这个帖子会更有说服力。"
    )


def _extract_ai_content(result: dict[str, Any]) -> str:
    choices = result.get("choices") or []
    if not choices:
        raise AIServiceError("DeepSeek 返回数据缺少 choices")
    message = choices[0].get("message") or {}
    content = str(message.get("content", "")).strip()
    if not content:
        raise AIServiceError("DeepSeek 返回内容为空")
    return content


def _call_with_requests(endpoint: str, headers: dict[str, str], payload: dict[str, Any]) -> str:
    import requests

    try:
        response = requests.post(endpoint, headers=headers, json=payload, timeout=60)
    except requests.RequestException as exc:
        raise AIServiceError("DeepSeek 调用失败，请检查网络或 API 配置") from exc

    if response.status_code >= 400:
        raise AIServiceError(f"DeepSeek 调用失败: HTTP {response.status_code}")

    try:
        result = response.json()
    except ValueError as exc:
        raise AIServiceError("DeepSeek 返回了非 JSON 数据") from exc
    return _extract_ai_content(result)


def _call_with_urllib(endpoint: str, headers: dict[str, str], payload: dict[str, Any]) -> str:
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(url=endpoint, data=body, headers=headers, method="POST")
    try:
        with request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
    except error.HTTPError as exc:
        raise AIServiceError(f"DeepSeek 调用失败: HTTP {exc.code}") from exc
    except Exception as exc:
        raise AIServiceError("DeepSeek 调用失败，请检查网络或 API 配置") from exc

    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AIServiceError("DeepSeek 返回了非 JSON 数据") from exc
    return _extract_ai_content(result)


def call_deepseek(prompt: str) -> str:
    global LAST_AI_CALL_AT

    api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        return _mock_ai_response(prompt)

    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").strip().rstrip("/")
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash").strip()
    endpoint = f"{base_url}/chat/completions"

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你是一个严谨的中文学习讨论助手。"},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    # Serialize real provider calls so direct API bursts do not exceed demo account limits.
    with AI_CALL_LOCK:
        min_interval = max(0.0, float(os.getenv("AI_MIN_INTERVAL_SECONDS", "0.8") or 0.0))
        elapsed = time.monotonic() - LAST_AI_CALL_AT
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)

        try:
            import requests  # noqa: F401
        except ImportError:
            use_requests = False
        else:
            use_requests = True

        try:
            if use_requests:
                content = _call_with_requests(endpoint, headers, payload)
            else:
                content = _call_with_urllib(endpoint, headers, payload)
        except AIServiceError:
            if os.getenv("AI_ALLOW_MOCK_FALLBACK", "false").lower() == "true":
                return _mock_ai_response(prompt, "真实 DeepSeek API 调用失败，已自动切换为模拟回复")
            raise
        finally:
            LAST_AI_CALL_AT = time.monotonic()

    return content
