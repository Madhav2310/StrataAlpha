"""Embedding job runner — generates vector embeddings for document chunks.



Uses the GenAI API gateway (OpenAI-compatible) to produce 1536-dim embeddings

via text-embedding-3-small. Batches chunks to minimize API calls.

"""



import logging



import tiktoken



from packages.clients.strata_clients.llm_gateway import get_embedding_model



logger = logging.getLogger(__name__)



# Batch size — keep small to avoid total-token-per-request limits

BATCH_SIZE = 16

MAX_TOKENS_PER_CHUNK = 8000  # text-embedding-3-small supports 8191 tokens



# Tokenizer for accurate truncation

_enc = tiktoken.get_encoding("cl100k_base")





def _truncate_to_token_limit(text: str, max_tokens: int = MAX_TOKENS_PER_CHUNK) -> str:

    """Truncate text to fit within token limit using actual tokenizer."""

    tokens = _enc.encode(text)

    if len(tokens) <= max_tokens:

        return text

    return _enc.decode(tokens[:max_tokens])





async def generate_embeddings(

    texts: list[str],

    batch_size: int = BATCH_SIZE,

) -> list[list[float]]:

    """Generate embeddings for a list of texts using the GenAI gateway.



    Args:

        texts: List of text strings to embed.

        batch_size: Number of texts per API call.



    Returns:

        List of embedding vectors (1536-dimensional float arrays).

    """

    if not texts:

        return []



    embedding_model = get_embedding_model()

    all_embeddings: list[list[float]] = []



    for i in range(0, len(texts), batch_size):

        batch = texts[i : i + batch_size]



        # Truncate each text to fit token limit

        batch = [_truncate_to_token_limit(t) for t in batch]



        try:

            embeddings = await embedding_model.aembed_documents(batch)

            all_embeddings.extend(embeddings)

            logger.debug(f"Embedded batch {i // batch_size + 1}, {len(batch)} texts")

        except Exception as e:

            # If batch fails, try each text individually

            logger.warning(f"Batch {i // batch_size + 1} failed, retrying individually: {e}")

            for text in batch:

                try:

                    single = await embedding_model.aembed_documents([text])

                    all_embeddings.extend(single)

                except Exception as e2:

                    logger.debug(f"Single text embed failed: {e2}")

                    all_embeddings.append([])



    successful = sum(1 for e in all_embeddings if e)

    logger.info(f"Generated {successful}/{len(texts)} embeddings ({len(texts) - successful} failed)")

    return all_embeddings





def generate_embeddings_sync(

    texts: list[str],

    batch_size: int = BATCH_SIZE,

) -> list[list[float]]:

    """Synchronous wrapper for embedding generation.



    Useful for scripts and migration jobs.

    """

    import asyncio



    return asyncio.run(generate_embeddings(texts, batch_size))


