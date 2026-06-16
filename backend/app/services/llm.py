"""Provider-agnostic LLM access.

The active provider/model are controlled entirely via configuration
(``LLM_PROVIDER`` / ``MODEL_NAME`` env vars), so swapping between Anthropic,
OpenAI, etc. requires no code changes - only ``langchain.chat_models.init_chat_model``.
"""

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from app.config import settings


def get_chat_model(temperature: float = 0.0) -> BaseChatModel:
    kwargs: dict = {}

    if settings.llm_provider == "anthropic" and settings.anthropic_api_key:
        kwargs["api_key"] = settings.anthropic_api_key
    elif settings.llm_provider == "openai" and settings.openai_api_key:
        kwargs["api_key"] = settings.openai_api_key

    return init_chat_model(
        model=settings.model_name,
        model_provider=settings.llm_provider,
        temperature=temperature,
        max_tokens=settings.max_tokens,
        **kwargs,
    )
