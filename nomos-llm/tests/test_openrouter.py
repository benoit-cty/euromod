"""OpenRouter's in-band errors (HTTP 200 with an `error` body) become what they say."""

import asyncio
import json

import httpx2
from nomos_llm.openrouter import RecoveringTransport, in_band_error

URL = "https://openrouter.ai/api/v1/chat/completions"
COMPLETION = {"id": "gen-1", "object": "chat.completion", "choices": [{"index": 0}], "provider": "MiniMax"}
GROQ_TOOL_CALL = {
    "id": "gen-2",
    "error": {
        "message": "Upstream error from Groq: Failed to call a function. Please adjust your prompt.",
        "code": 400,
        "metadata": {"error_type": "invalid_request"},
    },
}
RATE_LIMIT = {"error": {"message": "minimax/minimax-m2.7 is temporarily rate-limited upstream", "code": 429}}


def _post(answers):
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        status, body = (
            answers[len(sent) - 1] if isinstance(answers[len(sent) - 1], tuple) else (200, answers[len(sent) - 1])
        )
        return httpx2.Response(status, json=body)

    async def go():
        async with httpx2.AsyncClient(transport=RecoveringTransport(httpx2.MockTransport(handler))) as client:
            return await client.post(URL, json={"model": "minimax/minimax-m2.7", "messages": []})

    return asyncio.run(go()), sent


def test_a_completion_passes_unchanged():
    response, sent = _post([COMPLETION])
    assert response.status_code == 200 and response.json() == COMPLETION and len(sent) == 1


def test_a_tool_call_the_host_could_not_parse_is_sent_once_to_another_host():
    # 2 Dec 2026 panel: «Upstream error from Groq: Failed to call a function», ~32 cases a run.
    response, sent = _post([GROQ_TOOL_CALL, COMPLETION])
    assert response.status_code == 200 and response.json()["provider"] == "MiniMax"
    assert "provider" not in sent[0]
    assert sent[1]["provider"] == {"ignore": ["Groq"]} and sent[1]["model"] == "minimax/minimax-m2.7"


def test_a_second_failure_is_the_http_error_it_states():
    response, sent = _post([GROQ_TOOL_CALL, GROQ_TOOL_CALL])
    assert len(sent) == 2 and response.status_code == 400
    assert "Failed to call a function" in response.json()["error"]["message"]


def test_with_no_other_host_the_first_hosts_failure_stands():
    # MiniMax M2.7 had Groq alone on OpenRouter on 2 Dec 2026.
    no_host = (404, {"error": {"message": "All providers have been ignored.", "code": 404}})
    response, sent = _post([GROQ_TOOL_CALL, no_host])
    assert len(sent) == 2 and response.status_code == 400
    assert "Failed to call a function" in response.json()["error"]["message"]


def test_an_in_band_rate_limit_is_a_429_so_the_sdk_retries_it():
    response, sent = _post([RATE_LIMIT])
    assert len(sent) == 1 and response.status_code == 429


def test_only_an_answer_without_choices_is_an_in_band_error():
    assert in_band_error(json.dumps(COMPLETION).encode()) is None
    assert in_band_error(b"not json") is None
    assert in_band_error(json.dumps(RATE_LIMIT).encode())["code"] == 429
