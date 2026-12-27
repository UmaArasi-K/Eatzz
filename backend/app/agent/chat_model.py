"""Builds the Azure OpenAI chat model used by Genie."""

from functools import lru_cache
from urllib.parse import urlsplit

from langchain_openai import AzureChatOpenAI
from pydantic import SecretStr

from app.config import get_settings


def _resource_endpoint(configured_endpoint: str) -> str:
    """Azure portals often show a longer URL; the client needs only scheme and host."""
    parts = urlsplit(configured_endpoint.strip())
    return f"{parts.scheme}://{parts.netloc}" if parts.netloc else configured_endpoint


@lru_cache
def azure_chat_model() -> AzureChatOpenAI:
    settings = get_settings()
    return AzureChatOpenAI(
        azure_endpoint=_resource_endpoint(settings.azure_openai_endpoint),
        api_key=SecretStr(settings.azure_openai_api_key),
        api_version=settings.api_version,
        azure_deployment=settings.llm_model,
        stream_usage=True,
        temperature=0,
        max_retries=4,
        timeout=60,
    )
