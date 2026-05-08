"""LLM Gateway — model-routing layer for StrataAlpha.



Routes requests to appropriate backing model based on task type:

- frontier: thesis decomposition, memo synthesis, critique (GPT-4o / Claude)

- fast: classification, tagging, extraction (GPT-4o-mini)

- embed: embeddings (text-embedding-3-small)



All calls go through the Visa GenAI API gateway which proxies to underlying providers.

"""



import os

from enum import Enum

from pathlib import Path

from typing import Any



from dotenv import load_dotenv

from langchain_openai import ChatOpenAI, OpenAIEmbeddings



# Ensure .env is loaded (idempotent — won't override existing env vars)

_env_path = Path(__file__).resolve().parents[3] / ".env"

load_dotenv(_env_path, override=False)





class ModelTier(str, Enum):

    """Model quality tiers for task-based routing."""

    frontier = "frontier"  # Complex reasoning: thesis decomposition, memo, critique

    fast = "fast"          # Simple extraction, classification, tagging

    embed = "embed"        # Embedding generation





# Default model mapping — override via env vars

_MODEL_MAP = {

    ModelTier.frontier: "gpt-5.4-mini",

    ModelTier.fast: "gpt-5.4-mini",

    ModelTier.embed: "text-embedding-3-small",

}





def _get_base_url() -> str:

    """Get the GenAI API base URL."""

    return os.getenv("MODEL_SERVICE_BASE_URL", "https://genai-api.visa.com") + "/v1"





def _get_api_key() -> str:

    """Get the JWT API key."""

    return os.getenv("OPENAI_API_KEY", "")





def _get_ca_bundle() -> str | None:

    """Get SSL cert bundle path."""

    return os.getenv("SSL_CERT_FILE") or os.getenv("REQUESTS_CA_BUNDLE")





def get_chat_model(

    tier: ModelTier = ModelTier.frontier,

    temperature: float = 0.0,

    model_override: str | None = None,

    **kwargs: Any,

) -> ChatOpenAI:

    """Get a ChatOpenAI instance routed through the GenAI gateway.



    Args:

        tier: Quality tier determining which model to use.

        temperature: Sampling temperature.

        model_override: Explicit model name (bypasses tier routing).

        **kwargs: Additional kwargs passed to ChatOpenAI.

    """

    model_name = model_override or os.getenv("FRONTIER_MODEL") or _MODEL_MAP[tier]

    base_url = _get_base_url()

    api_key = _get_api_key()

    ca_bundle = _get_ca_bundle()



    # Set SSL cert for httpx (used by langchain-openai under the hood)

    if ca_bundle:

        os.environ.setdefault("SSL_CERT_FILE", ca_bundle)



    return ChatOpenAI(

        model=model_name,

        temperature=temperature,

        base_url=base_url,

        api_key=api_key,

        **kwargs,

    )





def get_embedding_model(

    model_override: str | None = None,

    **kwargs: Any,

) -> OpenAIEmbeddings:

    """Get an embedding model instance.



    Args:

        model_override: Explicit model name.

        **kwargs: Additional kwargs passed to OpenAIEmbeddings.

    """

    model_name = model_override or os.getenv("EMBEDDING_MODEL") or _MODEL_MAP[ModelTier.embed]

    base_url = _get_base_url()

    api_key = _get_api_key()

    ca_bundle = _get_ca_bundle()



    if ca_bundle:

        os.environ.setdefault("SSL_CERT_FILE", ca_bundle)



    return OpenAIEmbeddings(

        model=model_name,

        base_url=base_url,

        api_key=api_key,

        **kwargs,

    )


