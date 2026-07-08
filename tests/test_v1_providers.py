from finopsbench_v1.providers import (
    LOCAL_API_BASE,
    OPENROUTER_API_BASE,
    ProviderSpec,
    resolve_provider,
)


def test_openrouter_prefix_is_stripped_and_routed():
    spec = resolve_provider("openrouter/openai/gpt-4o-mini")
    assert spec == ProviderSpec(
        kind="openai_like",
        model="openai/gpt-4o-mini",
        api_base=OPENROUTER_API_BASE,
        api_key_env="OPENROUTER_API_KEY",
    )


def test_claude_routes_to_anthropic():
    spec = resolve_provider("claude-sonnet-4-0")
    assert spec.kind == "anthropic"
    assert spec.model == "claude-sonnet-4-0"


def test_local_flag_routes_to_localhost():
    spec = resolve_provider("Qwen/Qwen3-8B", local=True)
    assert spec.kind == "openai_like"
    assert spec.api_base == LOCAL_API_BASE


def test_explicit_api_base_wins_over_local_default():
    spec = resolve_provider("deepseek-chat", api_base="https://api.deepseek.com/v1")
    assert spec.kind == "openai_like"
    assert spec.api_base == "https://api.deepseek.com/v1"


def test_openrouter_with_explicit_api_base_keeps_it():
    spec = resolve_provider("openrouter/openai/gpt-4o-mini", api_base="https://proxy.example/v1")
    assert spec.api_base == "https://proxy.example/v1"
    assert spec.api_key_env == "OPENROUTER_API_KEY"


def test_default_routes_to_openai():
    spec = resolve_provider("gpt-4.1")
    assert spec == ProviderSpec(kind="openai", model="gpt-4.1")
