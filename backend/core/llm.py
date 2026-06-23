"""
LiteLLM wrapper — unified multi-provider LLM access for FreightAI agents.

Supported providers (set LLM_PROVIDER in .env):
  anthropic  → Claude Sonnet/Haiku  (default)
  openai     → GPT-4o / GPT-4o-mini
  gemini     → Gemini 2.5 Pro / 2.5 Flash
  genailab   → TCS GenAI Lab MaaS (https://genailab.tcs.in/)
               Supports azure/, azure_ai/ and gemini/ model prefixes

Default model pairs per provider (override with MODEL_HEAVY / MODEL_LIGHT):
  anthropic : claude-sonnet-4-6 / claude-haiku-4-5-20251001
  openai    : gpt-4o / gpt-4o-mini
  gemini    : gemini/gemini-2.5-pro / gemini/gemini-2.5-flash
  genailab  : azure/genailab-maas-gpt-4o / azure/genailab-maas-gpt-4.1-mini
"""
import litellm
from litellm import ModelResponse

from backend.config import settings

# Silence litellm verbose logging
litellm.suppress_debug_info = True

# Default model pairs per provider (heavy=vision+complex, light=text-only fast)
_PROVIDER_DEFAULTS: dict[str, tuple[str, str]] = {
    "anthropic": (
        "anthropic/claude-sonnet-4-6",
        "anthropic/claude-haiku-4-5-20251001",
    ),
    "openai": (
        "gpt-4o",
        "gpt-4o-mini",
    ),
    "gemini": (
        "gemini/gemini-2.5-pro",
        "gemini/gemini-2.5-flash",
    ),
    "genailab": (
        "azure/genailab-maas-gpt-4o",
        "azure/genailab-maas-gpt-4.1-mini",
    ),
}


def _resolve_model(alias: str) -> str:
    """Return the LiteLLM model string for 'heavy' or 'light' alias."""
    if alias == "heavy":
        if settings.model_heavy:
            return settings.model_heavy
        return _PROVIDER_DEFAULTS.get(settings.llm_provider, _PROVIDER_DEFAULTS["anthropic"])[0]
    if alias == "light":
        if settings.model_light:
            return settings.model_light
        return _PROVIDER_DEFAULTS.get(settings.llm_provider, _PROVIDER_DEFAULTS["anthropic"])[1]
    return alias  # caller passed an explicit model string


def _call_kwargs() -> dict:
    """Build provider-specific kwargs for litellm.completion()."""
    provider = settings.llm_provider

    if provider == "anthropic":
        return {"api_key": settings.anthropic_api_key}

    if provider == "openai":
        kwargs = {"api_key": settings.openai_api_key}
        if settings.openai_api_base:
            kwargs["api_base"] = settings.openai_api_base
        return kwargs

    if provider == "gemini":
        return {"api_key": settings.google_api_key}

    if provider == "genailab":
        return {
            "api_key": settings.genailab_api_key,
            "api_base": settings.genailab_api_base,
        }

    return {}


def _parse_response(response: ModelResponse) -> tuple[str, int, int]:
    text = (response.choices[0].message.content or "").strip()
    usage = response.usage or {}
    input_tokens = getattr(usage, "prompt_tokens", 0) or 0
    output_tokens = getattr(usage, "completion_tokens", 0) or 0
    return text, input_tokens, output_tokens


def complete(
    model_alias: str,
    system: str,
    user_message: str,
    max_tokens: int = 1024,
) -> tuple[str, int, int]:
    """
    Text-only LLM call via LiteLLM.
    model_alias: 'heavy', 'light', or an explicit LiteLLM model string.
    Returns (text, input_tokens, output_tokens).
    """
    model = _resolve_model(model_alias)
    kwargs = _call_kwargs()

    response = litellm.completion(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user_message},
        ],
        max_tokens=max_tokens,
        **kwargs,
    )
    return _parse_response(response)


def complete_multimodal(
    model_alias: str,
    system: str,
    frames_b64: list[str],
    text_prompt: str,
    max_tokens: int = 1024,
) -> tuple[str, int, int]:
    """
    Multimodal (vision) LLM call via LiteLLM.
    Uses OpenAI image_url format — LiteLLM auto-translates to each provider's native format:
      Anthropic → {"type": "image", "source": {"type": "base64", ...}}
      OpenAI    → {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,..."}}
      Gemini    → handles via google-generativeai internally

    model_alias: 'heavy', 'light', or an explicit LiteLLM model string.
    Returns (text, input_tokens, output_tokens).
    """
    model = _resolve_model(model_alias)
    kwargs = _call_kwargs()

    content: list[dict] = []
    for b64 in frames_b64:
        content.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
        })
    content.append({"type": "text", "text": text_prompt})

    response = litellm.completion(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": content},
        ],
        max_tokens=max_tokens,
        **kwargs,
    )
    return _parse_response(response)


def active_models() -> dict[str, str]:
    """Return the currently active heavy/light model strings (for audit logging)."""
    return {
        "provider": settings.llm_provider,
        "heavy": _resolve_model("heavy"),
        "light": _resolve_model("light"),
    }
