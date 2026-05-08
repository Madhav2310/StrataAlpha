"""Citation assembly helpers for retrieved evidence.



Transforms raw retrieval results into citation-ready objects that

can be rendered in memos and the UI source pane.

"""



from dataclasses import dataclass



from packages.retrieval.strata_retrieval.hybrid_search import RetrievalResult





@dataclass

class Citation:

    """A citation object ready for memo rendering and UI display."""



    citation_key: str  # e.g., "[1]", "[2]"

    chunk_id: str

    document_id: str

    company_id: str | None = None

    document_title: str = ""

    section_title: str = ""

    section_label: str = ""

    filing_date: str = ""

    fiscal_year: int | None = None

    fiscal_quarter: int | None = None

    doc_type: str = ""

    text_snippet: str = ""  # First ~200 chars of chunk text

    full_text: str = ""

    similarity: float = 0.0

    url: str = ""





def build_citations(

    results: list[RetrievalResult],

    start_index: int = 1,

    snippet_length: int = 200,

) -> list[Citation]:

    """Convert retrieval results into numbered citations.



    Args:

        results: List of RetrievalResult from hybrid search.

        start_index: Starting citation number.

        snippet_length: Length of text snippet for preview.



    Returns:

        List of Citation objects with sequential keys.

    """

    citations: list[Citation] = []



    for i, result in enumerate(results):

        snippet = result.text[:snippet_length]

        if len(result.text) > snippet_length:

            last_space = snippet.rfind(" ")

            if last_space > snippet_length // 2:

                snippet = snippet[:last_space] + "..."

            else:

                snippet += "..."



        citations.append(

            Citation(

                citation_key=f"[{start_index + i}]",

                chunk_id=result.chunk_id,

                document_id=result.document_id,

                company_id=result.company_id,

                document_title=result.document_title or "",

                section_title=result.section_title or "",

                section_label=result.section_label or "",

                filing_date=result.filing_date or "",

                fiscal_year=result.fiscal_year,

                fiscal_quarter=result.fiscal_quarter,

                doc_type=result.doc_type or "",

                text_snippet=snippet,

                full_text=result.text,

                similarity=result.similarity,

            )

        )



    return citations





def format_citations_for_prompt(citations: list[Citation]) -> str:

    """Format citations into a string suitable for LLM prompts.



    Produces a numbered list with source metadata that agents

    can reference when generating memos.

    """

    if not citations:

        return "No source evidence available."



    lines = []

    for citation in citations:

        source_info = f"{citation.doc_type}"

        if citation.fiscal_year:

            source_info += f" FY{citation.fiscal_year}"

            if citation.fiscal_quarter:

                source_info += f"Q{citation.fiscal_quarter}"

        if citation.section_label:

            source_info += f" ({citation.section_label})"



        lines.append(

            f"{citation.citation_key} [{source_info}] {citation.document_title}\n"

            f"   {citation.text_snippet}"

        )



    return "\n\n".join(lines)


