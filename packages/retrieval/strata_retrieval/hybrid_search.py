"""Hybrid search — vector + keyword + metadata filter in one SQL query.



This is the core retrieval engine for StrataAlpha. It combines:

1. Vector similarity search (pgvector cosine distance)

2. Full-text keyword matching (tsvector)

3. Structured metadata filters (company, doc type, date range, section)



All in a single PostgreSQL query, which is the architectural reason

we chose pgvector over a separate vector database.

"""



import logging

from dataclasses import dataclass, field

from datetime import datetime

from typing import Any



from sqlalchemy import text

from sqlalchemy.ext.asyncio import AsyncSession



logger = logging.getLogger(__name__)





@dataclass

class RetrievalFilter:

    """Structured filters for hybrid search."""



    company_id: str | None = None

    company_ids: list[str] | None = None

    doc_types: list[str] | None = None  # ["10k", "10q", "earnings_transcript"]

    section_labels: list[str] | None = None  # ["mda", "risk_factors"]

    date_from: datetime | None = None

    date_to: datetime | None = None

    fiscal_year: int | None = None

    fiscal_quarter: int | None = None





@dataclass

class RetrievalResult:

    """A single retrieval result with similarity score and metadata."""



    chunk_id: str

    document_id: str

    section_id: str | None

    text: str

    similarity: float

    keyword_match: bool = False

    company_id: str | None = None

    doc_type: str | None = None

    section_label: str | None = None

    section_title: str | None = None

    document_title: str | None = None

    filing_date: str | None = None

    fiscal_year: int | None = None

    fiscal_quarter: int | None = None

    metadata: dict = field(default_factory=dict)





@dataclass

class SearchResponse:

    """Response from a hybrid search query."""



    results: list[RetrievalResult] = field(default_factory=list)

    total_candidates: int = 0

    query_text: str = ""

    embedding_used: bool = False





async def hybrid_search(

    session: AsyncSession,

    query_embedding: list[float],

    query_text: str | None = None,

    filters: RetrievalFilter | None = None,

    top_k: int = 12,

    candidate_pool: int = 50,

    min_similarity: float = 0.3,

) -> SearchResponse:

    """Execute hybrid search combining vector similarity, keyword matching, and filters.



    This implements the retrieval SQL pattern from the architecture doc:

    - Filter by company, doc type, date range

    - Score by vector cosine similarity

    - Optionally boost results that match keyword query

    - Return top_k results ordered by combined score



    Args:

        session: Async SQLAlchemy session.

        query_embedding: 1536-dim embedding of the search query.

        query_text: Optional keyword query for full-text matching.

        filters: Structured metadata filters.

        top_k: Number of results to return.

        candidate_pool: Number of vector candidates to consider before filtering.

        min_similarity: Minimum cosine similarity threshold.



    Returns:

        SearchResponse with ranked results.

    """

    if filters is None:

        filters = RetrievalFilter()



    # Build the dynamic SQL query

    sql_parts = []

    params: dict[str, Any] = {

        "query_embedding": str(query_embedding),

        "candidate_pool": candidate_pool,

        "top_k": top_k,

        "min_similarity": min_similarity,

    }



    # WHERE clauses for filtering

    where_clauses = ["1=1"]



    if filters.company_id:

        where_clauses.append("d.company_id = :company_id")

        params["company_id"] = filters.company_id

    elif filters.company_ids:

        where_clauses.append("d.company_id = ANY(:company_ids)")

        params["company_ids"] = filters.company_ids



    if filters.doc_types:

        where_clauses.append("d.doc_type = ANY(:doc_types)")

        params["doc_types"] = filters.doc_types



    if filters.date_from:

        where_clauses.append("d.published_at >= :date_from")

        params["date_from"] = filters.date_from



    if filters.date_to:

        where_clauses.append("d.published_at <= :date_to")

        params["date_to"] = filters.date_to



    if filters.fiscal_year:

        where_clauses.append("d.fiscal_year = :fiscal_year")

        params["fiscal_year"] = filters.fiscal_year



    if filters.fiscal_quarter:

        where_clauses.append("d.fiscal_quarter = :fiscal_quarter")

        params["fiscal_quarter"] = filters.fiscal_quarter



    if filters.section_labels:

        where_clauses.append("ds.label = ANY(:section_labels)")

        params["section_labels"] = filters.section_labels



    where_sql = " AND ".join(where_clauses)



    # Keyword matching clause (optional boost)

    keyword_clause = ""

    keyword_select = "FALSE AS keyword_match"

    if query_text:

        keyword_clause = "OR dc.tsv @@ plainto_tsquery('english', :query_text)"

        keyword_select = "(dc.tsv @@ plainto_tsquery('english', :query_text)) AS keyword_match"

        params["query_text"] = query_text



    # Main hybrid query

    # Use cast(:query_embedding AS vector) to avoid psycopg3 :: parsing issues

    sql = f"""

    WITH candidates AS (

        SELECT

            dc.id AS chunk_id,

            dc.document_id,

            dc.section_id,

            dc.text,

            dc.token_count,

            dc.metadata AS chunk_metadata,

            d.company_id,

            d.doc_type,

            d.title AS document_title,

            d.published_at,

            d.fiscal_year,

            d.fiscal_quarter,

            ds.label AS section_label,

            ds.title AS section_title,

            1 - (dc.embedding <=> cast(:query_embedding AS vector)) AS similarity,

            {keyword_select}

        FROM document_chunk dc

        JOIN document d ON d.id = dc.document_id

        LEFT JOIN document_section ds ON ds.id = dc.section_id

        WHERE {where_sql}

            AND dc.embedding IS NOT NULL

        ORDER BY dc.embedding <=> cast(:query_embedding AS vector)

        LIMIT :candidate_pool

    )

    SELECT *

    FROM candidates

    WHERE similarity >= :min_similarity

    ORDER BY

        CASE WHEN keyword_match THEN similarity * 1.15 ELSE similarity END DESC

    LIMIT :top_k

    """



    try:

        result = await session.execute(text(sql), params)

        rows = result.mappings().all()

    except Exception as e:

        logger.error(f"Hybrid search query failed: {e}")

        return SearchResponse(query_text=query_text or "", embedding_used=True)



    # Map rows to RetrievalResult objects

    results: list[RetrievalResult] = []

    for row in rows:

        results.append(

            RetrievalResult(

                chunk_id=str(row["chunk_id"]),

                document_id=str(row["document_id"]),

                section_id=str(row["section_id"]) if row["section_id"] else None,

                text=row["text"],

                similarity=float(row["similarity"]),

                keyword_match=bool(row["keyword_match"]),

                company_id=str(row["company_id"]) if row["company_id"] else None,

                doc_type=str(row["doc_type"]) if row["doc_type"] else None,

                section_label=str(row["section_label"]) if row["section_label"] else None,

                section_title=row["section_title"],

                document_title=row["document_title"],

                filing_date=str(row["published_at"]) if row.get("published_at") else None,

                fiscal_year=row.get("fiscal_year"),

                fiscal_quarter=row.get("fiscal_quarter"),

                metadata=dict(row.get("chunk_metadata", {})) if row.get("chunk_metadata") else {},

            )

        )



    logger.info(

        f"Hybrid search returned {len(results)} results "

        f"(query_text={query_text!r}, company={filters.company_id})"

    )



    return SearchResponse(

        results=results,

        total_candidates=len(rows),

        query_text=query_text or "",

        embedding_used=True,

    )





async def search_by_keyword_only(

    session: AsyncSession,

    query_text: str,

    filters: RetrievalFilter | None = None,

    top_k: int = 20,

) -> SearchResponse:

    """Full-text keyword search without vector similarity.



    Useful for exact term matching or when embeddings aren't available.

    """

    if filters is None:

        filters = RetrievalFilter()



    where_clauses = ["dc.tsv @@ plainto_tsquery('english', :query_text)"]

    params: dict[str, Any] = {"query_text": query_text, "top_k": top_k}



    if filters.company_id:

        where_clauses.append("d.company_id = :company_id")

        params["company_id"] = filters.company_id

    elif filters.company_ids:

        where_clauses.append("d.company_id = ANY(:company_ids)")

        params["company_ids"] = filters.company_ids



    if filters.doc_types:

        where_clauses.append("d.doc_type = ANY(:doc_types)")

        params["doc_types"] = filters.doc_types



    if filters.date_from:

        where_clauses.append("d.published_at >= :date_from")

        params["date_from"] = filters.date_from



    where_sql = " AND ".join(where_clauses)



    sql = f"""

    SELECT

        dc.id AS chunk_id,

        dc.document_id,

        dc.section_id,

        dc.text,

        d.company_id,

        d.doc_type,

        d.title AS document_title,

        d.published_at,

        ds.label AS section_label,

        ds.title AS section_title,

        ts_rank_cd(dc.tsv, plainto_tsquery('english', :query_text)) AS rank

    FROM document_chunk dc

    JOIN document d ON d.id = dc.document_id

    LEFT JOIN document_section ds ON ds.id = dc.section_id

    WHERE {where_sql}

    ORDER BY rank DESC

    LIMIT :top_k

    """



    try:

        result = await session.execute(text(sql), params)

        rows = result.mappings().all()

    except Exception as e:

        logger.error(f"Keyword search failed: {e}")

        return SearchResponse(query_text=query_text, embedding_used=False)



    results = [

        RetrievalResult(

            chunk_id=str(row["chunk_id"]),

            document_id=str(row["document_id"]),

            section_id=str(row["section_id"]) if row["section_id"] else None,

            text=row["text"],

            similarity=float(row["rank"]),

            keyword_match=True,

            company_id=str(row["company_id"]) if row["company_id"] else None,

            doc_type=str(row["doc_type"]) if row["doc_type"] else None,

            section_label=str(row["section_label"]) if row["section_label"] else None,

            section_title=row["section_title"],

            document_title=row["document_title"],

        )

        for row in rows

    ]



    return SearchResponse(

        results=results,

        total_candidates=len(rows),

        query_text=query_text,

        embedding_used=False,

    )


