"""Search endpoints — hybrid retrieval over documents.



Exposes the retrieval layer as an API for the frontend and agents.

"""



from datetime import datetime



from fastapi import APIRouter, Depends

from pydantic import BaseModel, Field

from sqlalchemy.ext.asyncio import AsyncSession



from packages.clients.strata_clients.llm_gateway import get_embedding_model

from packages.db.strata_db.session import get_db_session

from packages.retrieval.strata_retrieval.hybrid_search import (

    RetrievalFilter,

    hybrid_search,

)



router = APIRouter(prefix="/search", tags=["search"])





class SearchRequest(BaseModel):

    """Request body for hybrid search."""



    query: str

    company_id: str | None = None

    company_ids: list[str] | None = None

    doc_types: list[str] | None = None

    section_labels: list[str] | None = None

    date_from: str | None = None

    date_to: str | None = None

    fiscal_year: int | None = None

    top_k: int = Field(default=12, le=50)





class SearchResult(BaseModel):

    """A single search result."""



    chunk_id: str

    document_id: str

    text: str

    similarity: float

    keyword_match: bool = False

    company_id: str | None = None

    doc_type: str | None = None

    section_label: str | None = None

    section_title: str | None = None

    document_title: str | None = None

    filing_date: str | None = None





class SearchResponse(BaseModel):

    """Response from search endpoint."""



    results: list[SearchResult] = Field(default_factory=list)

    total: int = 0

    query: str = ""





@router.post("", response_model=SearchResponse)

async def search_documents(

    request: SearchRequest,

    db: AsyncSession = Depends(get_db_session),

):

    """Hybrid search across document chunks.



    Combines vector similarity (semantic) and keyword matching (BM25-style)

    with structured metadata filters (company, doc type, date, section).

    """

    embedding_model = get_embedding_model()



    # Embed the query

    query_embedding = await embedding_model.aembed_query(request.query)



    # Build filters

    filters = RetrievalFilter(

        company_id=request.company_id,

        company_ids=request.company_ids,

        doc_types=request.doc_types,

        section_labels=request.section_labels,

        date_from=datetime.fromisoformat(request.date_from) if request.date_from else None,

        date_to=datetime.fromisoformat(request.date_to) if request.date_to else None,

        fiscal_year=request.fiscal_year,

    )



    # Run hybrid search

    search_response = await hybrid_search(

        session=db,

        query_embedding=query_embedding,

        query_text=request.query,

        filters=filters,

        top_k=request.top_k,

    )



    # Map to API response

    results = [

        SearchResult(

            chunk_id=r.chunk_id,

            document_id=r.document_id,

            text=r.text,

            similarity=r.similarity,

            keyword_match=r.keyword_match,

            company_id=r.company_id,

            doc_type=r.doc_type,

            section_label=r.section_label,

            section_title=r.section_title,

            document_title=r.document_title,

            filing_date=r.filing_date,

        )

        for r in search_response.results

    ]



    return SearchResponse(

        results=results,

        total=len(results),

        query=request.query,

    )


