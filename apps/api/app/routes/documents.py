"""Document and ingestion endpoints — trigger ingestion and browse documents."""



from uuid import UUID



from fastapi import APIRouter, Depends, HTTPException, Query

from pydantic import BaseModel, Field

from sqlalchemy import func, select

from sqlalchemy.ext.asyncio import AsyncSession



from packages.db.strata_db.models.documents import Document, DocumentChunk, DocumentSection

from packages.db.strata_db.session import get_db_session



router = APIRouter(prefix="/documents", tags=["documents"])





class IngestRequest(BaseModel):

    """Request to ingest filings for a company."""



    ticker: str | None = None

    cik: str | None = None

    company_id: str | None = None

    filing_types: list[str] = Field(default_factory=lambda: ["10-K", "10-Q"])

    max_filings: int = 5





class IngestResponse(BaseModel):

    """Response from an ingestion run."""



    ticker: str = ""

    cik: str = ""

    total_filings: int = 0

    successful: int = 0

    skipped: int = 0

    failed: int = 0

    results: list[dict] = Field(default_factory=list)





@router.post("/ingest", response_model=IngestResponse)

async def ingest_filings(request: IngestRequest):

    """Trigger SEC filing ingestion for a company.



    Fetches filings from EDGAR, parses, chunks, embeds, and stores.

    This runs synchronously for now; in production would be queued.

    """

    from apps.ingestion.ingestion.jobs.ingest_pipeline import ingest_company_filings



    result = await ingest_company_filings(

        ticker=request.ticker,

        cik=request.cik,

        company_id=request.company_id,

        filing_types=request.filing_types,

        max_filings=request.max_filings,

        db_session=None,  # No DB for now — will wire when DB is connected

    )



    return IngestResponse(

        ticker=result.ticker,

        cik=result.cik,

        total_filings=result.total_filings,

        successful=result.successful,

        skipped=result.skipped,

        failed=result.failed,

        results=[

            {

                "accession": r.filing_accession,

                "status": r.status,

                "sections": r.sections_created,

                "chunks": r.chunks_created,

                "embeddings": r.embeddings_generated,

                "error": r.error,

            }

            for r in result.results

        ],

    )





@router.get("")

async def list_documents(

    company_id: str | None = None,

    doc_type: str | None = None,

    limit: int = Query(default=20, le=100),

    offset: int = Query(default=0, ge=0),

    db: AsyncSession = Depends(get_db_session),

):

    """List documents with optional filters."""

    query = select(Document)



    if company_id:

        query = query.where(Document.company_id == UUID(company_id))

    if doc_type:

        query = query.where(Document.doc_type == doc_type)



    count_query = select(func.count()).select_from(query.subquery())

    total = (await db.execute(count_query)).scalar() or 0



    query = query.order_by(Document.published_at.desc()).offset(offset).limit(limit)

    result = await db.execute(query)

    docs = result.scalars().all()



    return {

        "documents": [

            {

                "id": str(d.id),

                "company_id": str(d.company_id) if d.company_id else None,

                "doc_type": d.doc_type.value if d.doc_type else None,

                "title": d.title,

                "published_at": str(d.published_at) if d.published_at else None,

                "fiscal_year": d.fiscal_year,

                "fiscal_quarter": d.fiscal_quarter,

                "source": d.source.value if d.source else None,

            }

            for d in docs

        ],

        "total": total,

        "limit": limit,

        "offset": offset,

    }





@router.get("/{document_id}")

async def get_document(document_id: str, db: AsyncSession = Depends(get_db_session)):

    """Get document detail including sections and chunk count."""

    result = await db.execute(select(Document).where(Document.id == UUID(document_id)))

    doc = result.scalar_one_or_none()

    if not doc:

        raise HTTPException(status_code=404, detail="Document not found")



    section_count = (await db.execute(

        select(func.count()).where(DocumentSection.document_id == doc.id)

    )).scalar() or 0



    chunk_count = (await db.execute(

        select(func.count()).where(DocumentChunk.document_id == doc.id)

    )).scalar() or 0



    return {

        "id": str(doc.id),

        "company_id": str(doc.company_id) if doc.company_id else None,

        "doc_type": doc.doc_type.value if doc.doc_type else None,

        "title": doc.title,

        "published_at": str(doc.published_at) if doc.published_at else None,

        "fiscal_year": doc.fiscal_year,

        "fiscal_quarter": doc.fiscal_quarter,

        "source": doc.source.value if doc.source else None,

        "url": doc.url,

        "section_count": section_count,

        "chunk_count": chunk_count,

    }





@router.get("/{document_id}/sections")

async def get_document_sections(document_id: str, db: AsyncSession = Depends(get_db_session)):

    """Get all sections for a document."""

    result = await db.execute(

        select(DocumentSection)

        .where(DocumentSection.document_id == UUID(document_id))

        .order_by(DocumentSection.section_order)

    )

    sections = result.scalars().all()



    return {

        "document_id": document_id,

        "sections": [

            {

                "id": str(s.id),

                "label": s.label.value if s.label else None,

                "title": s.title,

                "section_order": s.section_order,

                "char_start": s.char_start,

                "char_end": s.char_end,

            }

            for s in sections

        ],

    }





@router.get("/{document_id}/chunks")

async def get_document_chunks(

    document_id: str,

    section_id: str | None = None,

    limit: int = Query(default=50, le=200),

    db: AsyncSession = Depends(get_db_session),

):

    """Get chunks for a document, optionally filtered by section."""

    query = select(DocumentChunk).where(DocumentChunk.document_id == UUID(document_id))



    if section_id:

        query = query.where(DocumentChunk.section_id == UUID(section_id))



    query = query.order_by(DocumentChunk.chunk_order).limit(limit)

    result = await db.execute(query)

    chunks = result.scalars().all()



    return {

        "document_id": document_id,

        "chunks": [

            {

                "id": str(c.id),

                "chunk_order": c.chunk_order,

                "text": c.text[:500],  # Truncate for listing

                "token_count": c.token_count,

                "section_id": str(c.section_id) if c.section_id else None,

            }

            for c in chunks

        ],

        "total": len(chunks),

    }


