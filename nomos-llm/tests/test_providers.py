from nomos_llm import env, providers


def test_settings_are_built_in_one_place():
    assert "temperature" not in providers.model_settings("azure_openai/gpt-6-luna", 0.2)
    assert providers.model_settings("anthropic/claude-sonnet-5", 0.0, timeout=5)["timeout"] == 5


def test_jrc_gpt_models_use_the_responses_api_but_open_weight_ones_do_not():
    # GPT@JRC answers 404 on /chat/completions for its GPT deployments.
    assert providers.uses_responses_api("jrc/gpt-6.1-sol")
    assert providers.uses_responses_api("jrc/o4-mini")
    for name in ("gpt-oss-120b", "qwen3.8-27b-fp8", "glm-5.3-flash"):
        assert not providers.uses_responses_api(f"jrc/{name}")
    assert "temperature" not in providers.model_settings("jrc/gpt-6.1-sol", 0.2)
    assert providers.model_settings("jrc/gpt-oss-120b", 0.2)["temperature"] == 0.2


def test_jrc_models_get_the_matching_pydantic_ai_class(monkeypatch):
    from pydantic_ai.models.openai import OpenAIChatModel, OpenAIResponsesModel

    monkeypatch.setenv("JRC_LLM_BASE_URL", "https://gateway.invalid/v1")
    assert isinstance(providers.get_model("jrc/gpt-6.1-sol"), OpenAIResponsesModel)
    assert isinstance(providers.get_model("jrc/gpt-oss-120b"), OpenAIChatModel)


def test_jrc_calls_outwait_the_gateways_per_minute_rate_limit(monkeypatch):
    monkeypatch.setenv("JRC_LLM_BASE_URL", "https://gateway.invalid/v1")
    for name in ("gpt-6.1-sol", "qwen3.8-27b-fp8"):
        client = providers.get_model(f"jrc/{name}").client
        assert client.max_retries == providers.JRC_MAX_RETRIES
        assert str(client.base_url).startswith("https://gateway.invalid/v1")


def test_openrouter_calls_outwait_an_upstream_rate_limit(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    client = providers.get_model("openrouter/minimax/minimax-m2.7").client
    assert client.max_retries == providers.OPENROUTER_MAX_RETRIES >= 10
    assert str(client.base_url).startswith("https://openrouter.ai/api/v1")


def test_current_claude_models_get_no_temperature_and_room_to_think():
    # «`temperature` is deprecated for this model» (claude-haiku-5-5, 26 Nov 2026).
    for name in ("claude-sonnet-5-5", "claude-haiku-5-5", "claude-opus-5-5", "claude-sonnet-5"):
        settings = providers.model_settings(f"anthropic/{name}", 0.2)
        assert "temperature" not in settings
        # They think by default and the thinking counts against max_tokens.
        assert settings["max_tokens"] == providers.ANTHROPIC_THINKING_MAX_TOKENS
    older = providers.model_settings("anthropic/claude-haiku-4-5", 0.2)
    assert older["temperature"] == 0.2 and older["max_tokens"] == providers.ANTHROPIC_MAX_TOKENS
    # A non-streaming request beyond 21 333 output tokens is refused by the Anthropic SDK.
    assert providers.ANTHROPIC_THINKING_MAX_TOKENS <= 21_333
    # The other providers are untouched.
    assert providers.model_settings("openrouter/minimax/minimax-m2.7", 0.2)["temperature"] == 0.2
    assert not providers.accepts_temperature("jrc/gpt-6.1-sol")


def test_the_output_tool_is_not_forced_where_claude_refuses_a_forced_tool_call(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    flag = "anthropic_supports_forced_tool_choice"
    # «tool_choice: type "tool" and "any" are not supported for this model» (claude-sonnet-5-5).
    for name in ("claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2"):
        profile = providers.get_model(f"anthropic/{name}").profile
        assert profile[flag] is False
        # Nothing else of the library's profile is lost.
        assert profile.get("supports_json_schema_output") is True
    # Haiku 5.5 and the generation before still take the forced call.
    for name in ("claude-haiku-5-5", "claude-sonnet-5", "claude-haiku-4-5"):
        assert providers.get_model(f"anthropic/{name}").profile.get(flag, True) is True


def test_an_endpoint_declared_in_the_environment_needs_no_code(monkeypatch):
    from pydantic_ai.models.openai import OpenAIChatModel, OpenAIResponsesModel

    monkeypatch.setenv("LOCAL_LLM_BASE_URL", "http://vllm.invalid:8000/v1")
    model = providers.get_model("local/llama-4-scout")
    assert isinstance(model, OpenAIChatModel)
    assert str(model.client.base_url).startswith("http://vllm.invalid:8000/v1")
    assert model.client.max_retries == providers.JRC_MAX_RETRIES
    assert providers.model_problem("local/llama-4-scout") is None
    # Chat completions unless the endpoint names its Responses models; temperature follows.
    assert providers.model_settings("local/llama-4-scout", 0.2)["temperature"] == 0.2
    monkeypatch.setenv("LOCAL_LLM_RESPONSES_MODELS", "^gpt-")
    monkeypatch.setenv("LOCAL_LLM_MAX_RETRIES", "3")
    responses = providers.get_model("local/gpt-6-mini")
    assert isinstance(responses, OpenAIResponsesModel) and responses.client.max_retries == 3
    assert "temperature" not in providers.model_settings("local/gpt-6-mini", 0.2)


def test_gpt_at_jrc_keeps_its_routing_without_any_new_setting(monkeypatch):
    for key in ("JRC_LLM_RESPONSES_MODELS", "JRC_LLM_MAX_RETRIES"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("JRC_LLM_BASE_URL", "https://gateway.invalid/v1")
    endpoint = providers.declared_endpoint("jrc")
    assert endpoint.max_retries == providers.JRC_MAX_RETRIES
    assert endpoint.responses_models.match("gpt-6.1-sol") and not endpoint.responses_models.match("gpt-oss-120b")


def test_the_worker_can_tell_which_models_cannot_be_called():
    env = {"ANTHROPIC_API_KEY": "k", "JRC_LLM_BASE_URL": "https://gateway.invalid/v1"}
    assert providers.model_problem("anthropic/claude-haiku-5-5", env) is None
    assert providers.model_problem("jrc/qwen3.8-27b-fp8", env) is None
    assert providers.model_problem("mock/extractor", env) is None
    assert "OPENROUTER_API_KEY" in providers.model_problem("openrouter/deepseek/deepseek-v4-flash", env)
    assert "LOCAL_LLM_BASE_URL" in providers.model_problem("local/llama-4-scout", env)
    assert "not a valid endpoint name" in providers.model_problem("My-Gateway/x", env)
    assert "<provider>/<model>" in providers.model_problem("claude-haiku-5-5", env)
    bad = {**env, "JRC_LLM_RESPONSES_MODELS": "gpt-("}
    assert "regular expression" in providers.model_problem("jrc/gpt-6.1-sol", bad)
    # A built-in name is never read as an endpoint, whatever the environment says.
    assert providers.declared_endpoint("openai", {"OPENAI_LLM_BASE_URL": "http://x.invalid"}) is None


def test_repo_root_holds_the_workspace():
    assert (env.repo_root() / "pyproject.toml").is_file()
