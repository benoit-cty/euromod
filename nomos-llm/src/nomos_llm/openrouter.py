"""OpenRouter's in-band errors, made into what they are.

OpenRouter answers an upstream provider's failure with HTTP 200 and a body holding
`error` instead of `choices`. The OpenAI SDK cannot read that as a completion, so
pydantic-ai reports «Invalid response … choices Input should be a valid list» — the
upstream message is lost, and the SDK never retries it, whatever it was.

On the 2 Dec 2026 MiniMax M2.7 panel ~32 of 250 cases per run ended that way, and the
body said «Upstream error from Groq: Failed to call a function. Please adjust your
prompt.»: Groq could not parse the tool call MiniMax wrote (the output tool carries the
structured answer). Partly chance — 24 cases of the 1 Dec runs failed so in one run and
passed in the other — and partly the prompt: 16 failed in both. A model served by vLLM,
as at JRC, returns such a call as text and pydantic-ai asks the model again; only Groq's
endpoint turns it into an error.

`RecoveringTransport` therefore:
- sends a request whose answer is a tool-call failure once more, to another host of the
  same model (`provider.ignore` names the host that failed): the same model answers, so
  the model string still says which model ran. When no other host serves it (OpenRouter
  answers 404 «All providers have been ignored»), the first host's failure stands;
- turns any other in-band error into the HTTP status it states, so a rate limit is
  retried like one (`OPENROUTER_MAX_RETRIES`) and the message reaches the error log.
"""

from __future__ import annotations

import json
import logging
import re

import httpx2

log = logging.getLogger(__name__)

#: The upstream answer that says the model's tool call could not be parsed.
_TOOL_CALL_FAILED = re.compile(r"failed to call a function", re.IGNORECASE)
#: «Upstream error from Groq: …» names the host.
_UPSTREAM = re.compile(r"Upstream error from ([^:]+):")


def in_band_error(body: bytes) -> dict | None:
    """The `error` object of a 200 answer that carries no completion, if it is one."""
    try:
        data = json.loads(body)
    except ValueError:
        return None
    if not isinstance(data, dict) or data.get("choices") or not isinstance(data.get("error"), dict):
        return None
    return data["error"]


def _status(error: dict) -> int:
    code = error.get("code")
    return code if isinstance(code, int) and 400 <= code <= 599 else 502


def _without_host(request: httpx2.Request, host: str) -> httpx2.Request:
    payload = json.loads(request.content)
    provider = dict(payload.get("provider") or {})
    provider["ignore"] = sorted({*provider.get("ignore", []), host})
    payload["provider"] = provider
    headers = {k: v for k, v in request.headers.items() if k.lower() != "content-length"}
    return httpx2.Request(
        request.method,
        request.url,
        headers=headers,
        content=json.dumps(payload).encode(),
        extensions=request.extensions,
    )


class RecoveringTransport(httpx2.AsyncBaseTransport):
    """Wraps the transport OpenRouter requests go through (see the module docstring)."""

    def __init__(self, inner: httpx2.AsyncBaseTransport | None = None) -> None:
        self._inner = inner or httpx2.AsyncHTTPTransport()

    async def _send(self, request: httpx2.Request) -> tuple[httpx2.Response, dict | None]:
        response = await self._inner.handle_async_request(request)
        if response.status_code != 200:
            return response, None
        body = await response.aread()
        await response.aclose()
        error = in_band_error(body)
        response = httpx2.Response(
            200 if error is None else _status(error),
            headers={
                k: v
                for k, v in response.headers.items()
                if k.lower() not in ("content-length", "content-encoding", "transfer-encoding")
            },
            content=body,
            request=request,
            extensions=response.extensions,
        )
        return response, error

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        response, error = await self._send(request)
        if error is None or not _TOOL_CALL_FAILED.search(str(error.get("message", ""))):
            return response
        host = _UPSTREAM.search(str(error.get("message", "")))
        if host is None:
            return response
        try:
            retry = _without_host(request, host.group(1).strip())
        except (ValueError, TypeError):
            return response
        log.warning("OpenRouter: %s could not parse the model's tool call; asking another host once", host.group(1))
        other, _ = await self._send(retry)
        if other.status_code == 404:
            # «All providers have been ignored»: no other host serves the model (MiniMax
            # M2.7 had Groq alone on 2 Dec 2026). The host's own failure is the answer.
            await other.aclose()
            return response
        return other

    async def aclose(self) -> None:
        await self._inner.aclose()
