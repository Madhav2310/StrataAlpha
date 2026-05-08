"""Filter helpers for retrieval queries.



Provides convenience functions to build RetrievalFilter objects

from thesis schemas, user requests, and API parameters.

"""



from datetime import datetime, timedelta, timezone



from packages.retrieval.strata_retrieval.hybrid_search import RetrievalFilter





def filters_from_thesis_schema(

    thesis_schema: dict,

    company_id: str | None = None,

    company_ids: list[str] | None = None,

    lookback_years: int = 3,

) -> RetrievalFilter:

    """Build retrieval filters from a parsed thesis schema.



    Derives doc types and date ranges from thesis metadata.

    """

    # Default doc types for thesis evidence gathering

    doc_types = ["10k", "10q", "earnings_transcript"]



    # If thesis mentions specific risk factors, include 8-K

    risk_flags = thesis_schema.get("risk_flags", [])

    if risk_flags:

        doc_types.append("8k")



    # Date range: lookback from now

    date_from = datetime.now(timezone.utc) - timedelta(days=365 * lookback_years)



    # Section hints from thesis type

    section_labels = None

    thesis_type = thesis_schema.get("thesis_type", "")

    if thesis_type in ("growth", "momentum"):

        section_labels = ["mda", "guidance", "business"]

    elif thesis_type in ("value", "contrarian"):

        section_labels = ["mda", "risk_factors", "financial_statements"]

    elif thesis_type == "event":

        section_labels = ["mda", "risk_factors", "other"]



    return RetrievalFilter(

        company_id=company_id,

        company_ids=company_ids,

        doc_types=doc_types,

        section_labels=section_labels,

        date_from=date_from,

    )





def filters_from_search_params(

    company_id: str | None = None,

    doc_types: list[str] | None = None,

    section_labels: list[str] | None = None,

    date_from: str | None = None,

    date_to: str | None = None,

    fiscal_year: int | None = None,

) -> RetrievalFilter:

    """Build filters from API search parameters."""

    return RetrievalFilter(

        company_id=company_id,

        doc_types=doc_types,

        section_labels=section_labels,

        date_from=datetime.fromisoformat(date_from) if date_from else None,

        date_to=datetime.fromisoformat(date_to) if date_to else None,

        fiscal_year=fiscal_year,

    )


