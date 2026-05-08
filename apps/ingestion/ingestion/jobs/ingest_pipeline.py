"""Ingestion pipeline orchestrator — connects SEC connector, parser, chunker, embedder.



Full pipeline: ticker/CIK → fetch filings → parse → section → chunk → embed → store in DB.

Designed for idempotency: re-running on a filing already ingested (by checksum) is a no-op.

"""



import logging

import uuid

from dataclasses import dataclass, field

from datetime import datetime, timezone



from apps.ingestion.ingestion.connectors.sec import (

    FilingContent,

    FilingMetadata,

    download_filing,

    get_company_filings,

    get_filings_for_ticker,

)

from apps.ingestion.ingestion.parsers.sec_parser import ParsedFiling, parse_sec_filing

from apps.ingestion.ingestion.chunkers.section_chunker import Chunk, chunk_document

from apps.ingestion.ingestion.jobs.embed import generate_embeddings



logger = logging.getLogger(__name__)





@dataclass

class IngestionResult:

    """Result of ingesting a single filing."""



    filing_accession: str

    document_id: str | None = None

    status: str = "success"  # success, skipped, failed

    sections_created: int = 0

    chunks_created: int = 0

    embeddings_generated: int = 0

    error: str = ""





@dataclass

class BatchIngestionResult:

    """Result of ingesting multiple filings."""



    ticker: str = ""

    cik: str = ""

    results: list[IngestionResult] = field(default_factory=list)

    total_filings: int = 0

    successful: int = 0

    skipped: int = 0

    failed: int = 0





async def ingest_single_filing(

    filing: FilingMetadata,

    company_id: str,

    db_session=None,

    skip_if_exists: bool = True,

) -> IngestionResult:

    """Ingest a single filing through the full pipeline.



    Steps:

        1. Download filing HTML

        2. Check if already ingested (by accession number)

        3. Parse HTML into sections

        4. Chunk sections

        5. Generate embeddings

        6. Store in database



    Args:

        filing: Filing metadata from SEC connector.

        company_id: UUID of the company in our DB.

        db_session: SQLAlchemy session (sync or async).

        skip_if_exists: Skip if accession number already in DB.



    Returns:

        IngestionResult with status and counts.

    """

    result = IngestionResult(filing_accession=filing.accession_number)



    try:

        # Step 1: Check for existing document (idempotency)

        if skip_if_exists and db_session:

            from packages.db.strata_db.models.documents import Document

            from sqlalchemy import select



            existing = await db_session.execute(

                select(Document).where(

                    Document.external_id == filing.accession_number,

                    Document.source == "sec",

                )

            )

            if existing.scalar_one_or_none():

                result.status = "skipped"

                logger.info(f"Skipping {filing.accession_number} — already ingested")

                return result



        # Step 2: Download filing

        logger.info(f"Downloading {filing.filing_type} {filing.accession_number}...")

        content = download_filing(filing)



        # Step 3: Parse HTML → text + sections

        parsed = parse_sec_filing(content.html_content, filing.filing_type)



        if not parsed.sections:

            result.status = "failed"

            result.error = "No sections extracted from filing"

            return result



        # Step 4: Chunk sections

        sections_for_chunker = [

            {

                "text": s.text,

                "label": s.label,

                "title": s.title,

                "section_order": s.section_order,

            }

            for s in parsed.sections

        ]

        chunks = chunk_document(sections_for_chunker)



        if not chunks:

            result.status = "failed"

            result.error = "No chunks produced from filing"

            return result



        # Step 5: Generate embeddings

        chunk_texts = [c.text for c in chunks]

        embeddings = await generate_embeddings(chunk_texts)



        # Step 6: Store in database

        if db_session:

            document_id = await _store_filing_in_db(

                db_session=db_session,

                filing=filing,

                content=content,

                parsed=parsed,

                chunks=chunks,

                embeddings=embeddings,

                company_id=company_id,

            )

            result.document_id = document_id



        result.sections_created = len(parsed.sections)

        result.chunks_created = len(chunks)

        result.embeddings_generated = sum(1 for e in embeddings if e)

        result.status = "success"



        logger.info(

            f"Ingested {filing.filing_type} {filing.accession_number}: "

            f"{result.sections_created} sections, {result.chunks_created} chunks, "

            f"{result.embeddings_generated} embeddings"

        )



    except Exception as e:

        result.status = "failed"

        result.error = str(e)

        logger.error(f"Failed to ingest {filing.accession_number}: {e}")



    return result





async def ingest_company_filings(

    ticker: str | None = None,

    cik: str | None = None,

    company_id: str | None = None,

    filing_types: list[str] | None = None,

    max_filings: int = 5,

    db_session=None,

) -> BatchIngestionResult:

    """Ingest all filings for a company.



    Args:

        ticker: Stock ticker (e.g., "AAPL"). Mutually exclusive with cik.

        cik: SEC CIK number. Mutually exclusive with ticker.

        company_id: UUID of the company in our DB.

        filing_types: Filing types to fetch (default: 10-K, 10-Q).

        max_filings: Max filings to ingest.

        db_session: Database session.



    Returns:

        BatchIngestionResult with per-filing results.

    """

    batch_result = BatchIngestionResult(

        ticker=ticker or "",

        cik=cik or "",

    )



    # Get filings from SEC

    if ticker:

        filings = get_filings_for_ticker(ticker, filing_types=filing_types, max_filings=max_filings)

    elif cik:

        filings = get_company_filings(cik, filing_types=filing_types, max_filings=max_filings)

    else:

        raise ValueError("Must provide either ticker or cik")



    batch_result.total_filings = len(filings)



    if not filings:

        logger.warning(f"No filings found for {ticker or cik}")

        return batch_result



    # Use a generated company_id if not provided

    if not company_id:

        company_id = str(uuid.uuid4())



    # Ingest each filing

    for filing in filings:

        result = await ingest_single_filing(

            filing=filing,

            company_id=company_id,

            db_session=db_session,

        )

        batch_result.results.append(result)



        if result.status == "success":

            batch_result.successful += 1

        elif result.status == "skipped":

            batch_result.skipped += 1

        else:

            batch_result.failed += 1



    logger.info(

        f"Batch ingestion for {ticker or cik}: "

        f"{batch_result.successful} success, {batch_result.skipped} skipped, "

        f"{batch_result.failed} failed out of {batch_result.total_filings}"

    )



    return batch_result





async def _store_filing_in_db(

    db_session,

    filing: FilingMetadata,

    content: FilingContent,

    parsed: ParsedFiling,

    chunks: list[Chunk],

    embeddings: list[list[float]],

    company_id: str,

) -> str:

    """Store parsed filing data in the database.



    Creates Document, DocumentSection, and DocumentChunk records.

    """

    from packages.db.strata_db.models.documents import Document, DocumentSection, DocumentChunk

    from packages.db.strata_db.models.enums import DocumentSource, DocumentType



    # Map filing type to our enum

    doc_type_map = {

        "10-K": DocumentType.ten_k,

        "10-K/A": DocumentType.ten_k,

        "10-Q": DocumentType.ten_q,

        "10-Q/A": DocumentType.ten_q,

        "8-K": DocumentType.eight_k,

        "DEF 14A": DocumentType.proxy,

    }

    doc_type = doc_type_map.get(filing.filing_type, DocumentType.ten_k)



    # Create Document record

    doc_id = str(uuid.uuid4())

    document = Document(

        id=uuid.UUID(doc_id),

        company_id=uuid.UUID(company_id),

        source=DocumentSource.sec,

        doc_type=doc_type,

        title=f"{filing.company_name} {filing.filing_type} {filing.filing_date}",

        external_id=filing.accession_number,

        url=filing.url,

        published_at=datetime.strptime(filing.filing_date, "%Y-%m-%d").replace(

            tzinfo=timezone.utc

        ) if filing.filing_date else None,

        fiscal_year=filing.fiscal_year,

        fiscal_quarter=filing.fiscal_quarter,

        checksum=content.checksum,

        metadata_={

            "company_name": filing.company_name,

            "ticker": filing.ticker,

            "period_of_report": filing.period_of_report,

        },

    )

    db_session.add(document)



    # Create DocumentSection records

    section_id_map: dict[int, str] = {}

    for section in parsed.sections:

        section_id = str(uuid.uuid4())

        section_id_map[section.section_order] = section_id



        db_section = DocumentSection(

            id=uuid.UUID(section_id),

            document_id=uuid.UUID(doc_id),

            label=section.label,

            title=section.title,

            section_order=section.section_order,

            char_start=section.char_start,

            char_end=section.char_end,

            text=section.text,

            metadata_={},

        )

        db_session.add(db_section)



    # Create DocumentChunk records with embeddings

    for i, chunk in enumerate(chunks):

        chunk_id = str(uuid.uuid4())

        section_order = chunk.metadata.get("section_order", 0)

        section_id = section_id_map.get(section_order)



        embedding_vec = embeddings[i] if i < len(embeddings) and embeddings[i] else None



        db_chunk = DocumentChunk(

            id=uuid.UUID(chunk_id),

            document_id=uuid.UUID(doc_id),

            section_id=uuid.UUID(section_id) if section_id else None,

            chunk_order=chunk.chunk_order,

            text=chunk.text,

            token_count=chunk.token_count,

            metadata_={

                "section_label": chunk.section_label,

                "section_title": chunk.section_title,

            },

        )

        # Set embedding if available and pgvector is installed

        if embedding_vec and hasattr(db_chunk, "embedding"):

            db_chunk.embedding = embedding_vec



        db_session.add(db_chunk)



    await db_session.flush()

    return doc_id


