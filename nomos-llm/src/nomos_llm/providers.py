"""Provider-agnostic LLM access, keyed on "<provider>/<model>" strings.

The provider prefix selects the PydanticAI model class and provider, so
swapping models is a config-string change (hard requirement — Activity 5
compares different LLMs). "mock/..." is handled by the callers and never
reaches this factory.

This is the shared base of the workflow (proposal, critique, chat) and the
ingest package's translator. It used to live in nomoscope_workflow.llm, so
the ingest package depended on the whole workflow for it (code audit 2.2).
"""

from __future__ import annotations

import logging
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass

from pydantic_ai import Agent
from pydantic_ai.settings import ModelSettings

log = logging.getLogger(__name__)

ANTHROPIC_MAX_TOKENS = 8000

#: Claude models that think by default (adaptive thinking; on Sonnet 5.5 it cannot be
#: switched off). The thinking counts against `max_tokens`, so the 8 000 of the older
#: models would cut a long reasoning off before any answer — what the routed reasoning
#: models did at 16 384 (ROUTED_MAX_OUTPUT). Thinking is wanted here, so the cap is raised
#: instead: 20 000 is about the most a non-streaming request may ask for (beyond 21 333
#: the Anthropic SDK refuses it, «Streaming is required for operations that may take
#: longer than 10 minutes»).
ANTHROPIC_THINKING_MAX_TOKENS = 20_000
_ANTHROPIC_THINKS_BY_DEFAULT = re.compile(r"^claude-(fable|mythos|opus-5|sonnet-5|haiku-5)")

#: Claude models that answer 400 to `temperature` («`temperature` is deprecated for this
#: model», claude-haiku-5-5, 26 Nov 2026). pydantic-ai 2.47 drops it by itself for the
#: families it knows, which do not include Haiku 5.5.
_ANTHROPIC_NO_SAMPLING = re.compile(r"^claude-(fable|mythos|opus-4-[78]|opus-5|sonnet-5|haiku-5)")

#: Claude models that answer 400 to a forced tool call («tool_choice: type "tool" and
#: "any" are not supported for this model», claude-sonnet-5-5, 26 Nov 2026) — and
#: PydanticAI's structured output IS a forced tool call. pydantic-ai 2.47 knows this of
#: the 5.1 generation only, so `get_model` says it in the model's profile: the output
#: tool is then asked with `tool_choice: auto`, and an answer in plain text is sent back
#: once for the tool call. Native structured output is not the way out: the API answers
#: «Schema is too complex» to ProposalDraft. Haiku 5.5, Sonnet 5 and Opus 5 still accept
#: the forced call.
_ANTHROPIC_NO_FORCED_TOOL = re.compile(r"^claude-(fable-5-[12]|mythos-5-[12]|opus-5-5|sonnet-5-5)")

#: Azure deployments of OpenAI's own GPT / o-series models. They go through the
#: Responses API: on /chat/completions gpt-6-luna refuses function tools while
#: reasoning is on — and PydanticAI's structured output IS a function tool, so
#: every propose/critique/chat call failed (job 90, 3 Nov 2026). Other Azure
#: deployments (Mistral, DeepSeek, …) are not served by /responses and stay on
#: chat completions.
_AZURE_RESPONSES_DEPLOYMENT = re.compile(r"^(gpt-|o\d)", re.IGNORECASE)

#: GPT@JRC serves OpenAI's own GPT models (Azure deployments behind the gateway: it
#: answers as «gpt-6.1-sol-PTU») on /responses only — /chat/completions says 404
#: «Resource not found» (25 Nov 2026). The open-weight models it hosts are on chat
#: completions only, gpt-oss-120b included despite its name.
_JRC_RESPONSES_MODEL = re.compile(r"^(gpt-(?!oss)|o\d)", re.IGNORECASE)

#: GPT@JRC rate-limits each key (headers on 25 Nov 2026: 60 requests/min, 3 at once,
#: 200 000 input and 40 000 output tokens/min) and answers 429 beyond. The OpenAI
#: SDK's default two retries back off ~1.5 s, which cannot outwait a per-minute
#: window: the first panel run recorded 9 of its first 12 cases as 429 errors. Ten
#: retries back off 0.5, 1, 2, 4, then 8 s each — about a minute in all.
JRC_MAX_RETRIES = 10

#: OpenRouter's shared pool for a model is rate-limited upstream: on the 1 Dec 2026
#: MiniMax M2.7 panel 96 of 500 cases ended on «429 … temporarily rate-limited
#: upstream» after the SDK's two quick retries. The same back-off as GPT@JRC's.
OPENROUTER_MAX_RETRIES = JRC_MAX_RETRIES


#: The providers this module knows by name. Any other prefix is an endpoint declared in
#: the environment (`declared_endpoint`) — GPT@JRC's `jrc/` is one.
BUILTIN_PROVIDERS = frozenset({"anthropic", "openai", "azure_openai", "openrouter", "together", "mock"})

#: What a declared endpoint's name may look like: it becomes part of variable names.
_ENDPOINT_NAME = re.compile(r"^[a-z][a-z0-9_]*$")

#: Before an endpoint's own setting: GPT@JRC's routing, verified on 25 Nov 2026.
_ENDPOINT_DEFAULTS = {"jrc": {"RESPONSES_MODELS": _JRC_RESPONSES_MODEL.pattern, "MAX_RETRIES": str(JRC_MAX_RETRIES)}}


@dataclass(frozen=True, slots=True)
class Endpoint:
    """An OpenAI-compatible endpoint declared in the environment, not in code.

    `<NAME>_LLM_BASE_URL` declares the endpoint `<name>/`; the other variables are optional:
    `<NAME>_LLM_API_KEY`, `<NAME>_LLM_RESPONSES_MODELS` (a regular expression: the served
    model names that go through the Responses API, the rest through chat completions) and
    `<NAME>_LLM_MAX_RETRIES` (10 by default: a gateway's per-minute rate limit outlasts the
    SDK's two). So a gateway or a local model server is added by settings, never by a
    rebuild, and its own prefix still says where each call goes.
    """

    name: str
    base_url: str
    api_key: str | None
    responses_models: re.Pattern[str] | None
    max_retries: int

    @property
    def variable_prefix(self) -> str:
        return endpoint_variable_prefix(self.name)


def endpoint_variable_prefix(name: str) -> str:
    """`jrc` -> `JRC_LLM`: where an endpoint's settings live."""
    return f"{name.upper()}_LLM"


def declared_endpoint(provider: str, env: Mapping[str, str] | None = None) -> Endpoint | None:
    """The endpoint `provider/` declared in `env` (default: the process environment), if any."""
    if provider in BUILTIN_PROVIDERS or not _ENDPOINT_NAME.match(provider):
        return None
    env = os.environ if env is None else env
    prefix = endpoint_variable_prefix(provider)
    defaults = _ENDPOINT_DEFAULTS.get(provider, {})

    def setting(key: str) -> str:
        value = env.get(f"{prefix}_{key}")
        return (value if value is not None else defaults.get(key, "")).strip()

    base_url = setting("BASE_URL")
    if not base_url:
        return None
    pattern = setting("RESPONSES_MODELS")
    try:
        responses = re.compile(pattern, re.IGNORECASE) if pattern else None
    except re.error as exc:
        raise ValueError(f"{prefix}_RESPONSES_MODELS is not a valid regular expression: {exc}") from exc
    retries = setting("MAX_RETRIES") or str(JRC_MAX_RETRIES)
    if not retries.isdigit():
        raise ValueError(f"{prefix}_MAX_RETRIES must be a whole number, not {retries!r}")
    return Endpoint(
        name=provider,
        base_url=base_url,
        api_key=setting("API_KEY") or None,
        responses_models=responses,
        max_retries=int(retries),
    )


#: The variables each built-in provider cannot run without (`model_problem`).
_BUILTIN_REQUIRED = {
    "anthropic": ("ANTHROPIC_API_KEY",),
    "openai": ("OPENAI_API_KEY",),
    "azure_openai": ("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "OPENAI_API_VERSION"),
    "openrouter": ("OPENROUTER_API_KEY",),
    "together": ("TOGETHER_API_KEY",),
}


def model_problem(model: str, env: Mapping[str, str] | None = None) -> str | None:
    """Why `model` cannot be called with `env` (default: the process environment), or None.

    What the worker checks before offering a model, so an analyst never picks one that
    fails on its first call. It reads settings only: it never calls the provider.
    """
    env = os.environ if env is None else env
    provider, slash, name = model.partition("/")
    if not slash or not name:
        return f"{model!r} is not '<provider>/<model>'"
    if provider == "mock":
        return None
    if provider in _BUILTIN_REQUIRED:
        missing = [key for key in _BUILTIN_REQUIRED[provider] if not env.get(key)]
        return f"{provider}/ needs {', '.join(missing)}" if missing else None
    try:
        endpoint = declared_endpoint(provider, env)
    except ValueError as exc:
        return str(exc)
    if endpoint is None:
        if not _ENDPOINT_NAME.match(provider):
            return f"{provider!r} is not a valid endpoint name (lower-case letters, digits and _)"
        return f"unknown provider {provider}/: declare it with {endpoint_variable_prefix(provider)}_BASE_URL"
    return None


def uses_responses_api(model: str) -> bool:
    """Whether a provider-prefixed model is called through the Responses API."""
    provider, _, name = model.partition("/")
    if provider not in BUILTIN_PROVIDERS and _ENDPOINT_NAME.match(provider):
        # The endpoint's routing rule whether or not its address is set here: what a
        # request to `jrc/gpt-6.1-sol` would look like does not depend on this process.
        pattern = os.environ.get(f"{endpoint_variable_prefix(provider)}_RESPONSES_MODELS")
        if pattern is None:
            pattern = _ENDPOINT_DEFAULTS.get(provider, {}).get("RESPONSES_MODELS", "")
        try:
            return bool(pattern.strip()) and bool(re.match(pattern.strip(), name, re.IGNORECASE))
        except re.error:
            return False  # model_problem reports it; get_model refuses the endpoint
    if provider != "azure_openai":
        return False
    deployment = name or os.environ.get("AZURE_OPENAI_DEPLOYMENT", "")
    return bool(_AZURE_RESPONSES_DEPLOYMENT.match(deployment))


#: Output cap sent to OpenRouter. Without one, a provider budgets the
#: prompt against window − ITS OWN default output reservation: in the
#: 14 Nov 2026 LT benchmark, OpenRouter fell back from a rate-limited Groq to
#: GMICloud (max output 176 947 tokens), which refused ~88k-token MiniMax M2.7
#: prompts as «context window exceeds limit» while Groq had taken 128k ones —
#: 14 of 234 cases crashed. The cap also stops a runaway answer: one MiniMax
#: call ran to 131 072 output tokens; 99 % stay under 7 740.
ROUTED_MAX_TOKENS = 16_384

#: Context windows (tokens) of the models a full retrieval can outgrow, keyed
#: by the name after the provider prefix; for a router, the smallest window
#: among the providers it may route to. A model not listed is never trimmed
#: (the Azure GPT deployments have room for every prompt the pipeline builds).
CONTEXT_WINDOWS: dict[str, int] = {
    "minimax/minimax-m2.7": 196_608,
    "mistralai/mistral-small-3.2-24b-instruct": 128_000,
    "google/gemma-4-31b-it": 262_144,
    "qwen/qwen3.8-27b": 262_144,  # native; OpenRouter's 1M is YaRN-extended
    # GPT@JRC (jrc/…), as its /models listing states them (25 Nov 2026)
    "gpt-oss-120b": 131_072,
    "qwen3.8-27b-fp8": 262_144,
    "glm-5.3-flash": 262_144,
    "glm-5.3-flash-coding": 262_144,
}

#: Reasoning models whose thinking counts against the output cap: on the
#: 17 Nov 2026 FR sample DeepSeek V4 Flash crashed 5 cases of 40 and
#: GLM-5.3-Flash 11 with "Model token limit (16384) exceeded before any
#: response". Both have 1M-token windows, so a larger reservation costs the
#: prompt nothing. Qwen3.8-27B lost one case of 40 the same way; its 262k window
#: still leaves the prompt about 192k tokens.
ROUTED_MAX_OUTPUT: dict[str, int] = {
    "deepseek/deepseek-v4-flash-0731": 65_536,
    "z-ai/glm-5.3-flash": 65_536,
    "z-ai/glm-5.3-flashx-legal": 65_536,
    "qwen/qwen3.8-27b": 65_536,
}

#: Characters per prompt token, on the safe side: MiniMax M2.7 measured
#: ~2.4 on Lithuanian law with the JSON parameter block (Phoenix, 14 Nov 2026).
CHARS_PER_TOKEN = 2.0
#: Headroom for the tool schema and message framing the request adds.
PROMPT_MARGIN_TOKENS = 4_096


def max_output_tokens(model: str) -> int | None:
    """The output cap sent with every request to `model`, if any."""
    provider, _, name = model.partition("/")
    if provider == "anthropic":
        return ANTHROPIC_THINKING_MAX_TOKENS if _ANTHROPIC_THINKS_BY_DEFAULT.match(name) else ANTHROPIC_MAX_TOKENS
    if provider == "openrouter":
        return ROUTED_MAX_OUTPUT.get(model.partition("/")[2], ROUTED_MAX_TOKENS)
    return None


def accepts_temperature(model: str) -> bool:
    """Whether `temperature` may be sent to a provider-prefixed model."""
    provider, _, name = model.partition("/")
    if provider == "anthropic":
        return not _ANTHROPIC_NO_SAMPLING.match(name)
    return not uses_responses_api(model)


def prompt_budget_chars(model: str) -> int | None:
    """How many characters of system + user prompt fit `model`'s window, or
    None when the model has no known window to respect."""
    window = CONTEXT_WINDOWS.get(model.partition("/")[2])
    if window is None:
        return None
    room = window - (max_output_tokens(model) or 0) - PROMPT_MARGIN_TOKENS
    return int(room * CHARS_PER_TOKEN)


def model_settings(model: str, temperature: float | None = None, timeout: float | None = None) -> ModelSettings:
    """The request settings every LLM call uses, in one place (the timeout
    included — `run_agent` used to add it afterwards).

    Reasoning models behind the Responses API reject `temperature` outright
    ("Unsupported parameter"), and so do the current Claude models, so it is
    only sent where it is accepted.
    """
    settings: ModelSettings = {}
    if timeout is not None:
        settings["timeout"] = timeout
    if temperature is not None and accepts_temperature(model):
        settings["temperature"] = temperature
    if (cap := max_output_tokens(model)) is not None:
        settings["max_tokens"] = cap
    return settings


def get_model(model: str):
    """Instantiate a PydanticAI model from a provider-prefixed name."""
    provider, _, name = model.partition("/")
    if provider == "anthropic":
        from pydantic_ai.models.anthropic import AnthropicModel

        claude = AnthropicModel(name)
        if _ANTHROPIC_NO_FORCED_TOOL.match(name):
            # The library's own profile for the model, with the one fact it lacks.
            return AnthropicModel(name, profile={**claude.profile, "anthropic_supports_forced_tool_choice": False})
        return claude
    if provider == "openai":
        from pydantic_ai.models.openai import OpenAIChatModel

        return OpenAIChatModel(name)
    if provider == "azure_openai":
        from pydantic_ai.models.openai import OpenAIChatModel
        from pydantic_ai.providers.azure import AzureProvider

        # AzureProvider reads AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY and
        # OPENAI_API_VERSION from the environment. The name after the slash IS
        # the deployment ("azure_openai/gpt-5.6-sol" -> deployment gpt-5.6-sol);
        # AZURE_OPENAI_DEPLOYMENT only fills in a bare "azure_openai". It must
        # never override an explicit name: when it did, every azure_openai/*
        # model — the model under test *and* the pinned judge — silently ran on
        # the one deployment in .env, and a Sol-vs-Luna eval compared Luna with
        # itself.
        deployment = name or os.environ.get("AZURE_OPENAI_DEPLOYMENT", "")
        if not deployment:
            raise ValueError(
                "azure_openai/ needs a deployment name after the slash (or AZURE_OPENAI_DEPLOYMENT as a default)"
            )
        if uses_responses_api(model):
            from pydantic_ai.models.openai import OpenAIResponsesModel

            return OpenAIResponsesModel(deployment, provider=AzureProvider())
        return OpenAIChatModel(deployment, provider=AzureProvider())
    if provider == "openrouter":
        import httpx2
        from pydantic_ai.models.openai import OpenAIChatModel
        from pydantic_ai.providers.openrouter import OpenRouterProvider

        from .openrouter import RecoveringTransport

        # OpenAI's default timeouts, as pydantic-ai sets them for a client it builds.
        http = httpx2.AsyncClient(timeout=httpx2.Timeout(600, connect=5), transport=RecoveringTransport())
        routed = OpenRouterProvider(http_client=http)
        client = routed.client.with_options(max_retries=OPENROUTER_MAX_RETRIES)
        return OpenAIChatModel(name, provider=OpenRouterProvider(openai_client=client))
    if provider == "together":
        from pydantic_ai.models.openai import OpenAIChatModel
        from pydantic_ai.providers.together import TogetherProvider

        return OpenAIChatModel(name, provider=TogetherProvider())
    endpoint = declared_endpoint(provider)
    if endpoint is not None:
        # An OpenAI-compatible endpoint declared in .env (GPT@JRC is `jrc/`, ADR 0004). Its
        # own prefix rather than "openai/" + env overrides for the same reason azure_openai/
        # is: the string must say where the call goes. The base URL and key are only ever
        # set on the worker.
        if not name:
            raise ValueError(f"{provider}/ needs the served model name after the slash")
        from openai import AsyncOpenAI
        from pydantic_ai.models.openai import OpenAIChatModel
        from pydantic_ai.providers.openai import OpenAIProvider

        client = AsyncOpenAI(
            base_url=endpoint.base_url,
            api_key=endpoint.api_key or "unset",
            max_retries=endpoint.max_retries,
        )
        gateway = OpenAIProvider(openai_client=client)
        if uses_responses_api(model):
            from pydantic_ai.models.openai import OpenAIResponsesModel

            return OpenAIResponsesModel(name, provider=gateway)
        return OpenAIChatModel(name, provider=gateway)
    declared = sorted(
        key[: -len("_LLM_BASE_URL")].lower() + "/"
        for key, value in os.environ.items()
        if key.endswith("_LLM_BASE_URL") and value.strip()
    )
    raise ValueError(
        f"Unknown provider prefix in {model!r}: {model_problem(model) or 'not callable'}"
        "; built in: anthropic/, openai/, azure_openai/, openrouter/, together/, mock/"
        + (f"; declared in .env: {', '.join(declared)}" if declared else "")
    )


def run_agent(
    model: str,
    system: str,
    user: str,
    output_type: type = str,
    temperature: float = 0.2,
    timeout: float | None = None,
):
    """One agent run: system + user prompt in, plain text or a schema instance out."""
    settings = model_settings(model, temperature, timeout)
    agent = Agent(
        get_model(model),
        output_type=output_type,
        instructions=system,
        model_settings=settings,
    )
    return agent.run_sync(user).output
