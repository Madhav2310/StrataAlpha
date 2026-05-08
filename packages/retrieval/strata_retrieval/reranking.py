"""Reranking utilities for retrieval results.



Provides score-based and LLM-based reranking to improve precision

after initial hybrid retrieval.

"""



import logging

from typing import Any



from packages.retrieval.strata_retrieval.hybrid_search import RetrievalResult



logger = logging.getLogger(__name__)





def rerank_by_section_priority(

    results: list[RetrievalResult],

    priority_labels: list[str] | None = None,

    boost_factor: float = 1.2,

) -> list[RetrievalResult]:

    """Rerank results by section priority.



    Boosts results from high-priority sections (e.g., MD&A, Risk Factors)

    for thesis-related queries.



    Args:

        results: Original search results.

        priority_labels: Section labels to boost.

        boost_factor: Multiplier for priority sections.



    Returns:

        Reranked results.

    """

    if not priority_labels:

        priority_labels = ["mda", "risk_factors", "guidance", "business"]



    for result in results:

        if result.section_label in priority_labels:

            result.similarity *= boost_factor



    results.sort(key=lambda r: r.similarity, reverse=True)

    return results





def deduplicate_results(

    results: list[RetrievalResult],

    similarity_threshold: float = 0.95,

) -> list[RetrievalResult]:

    """Remove near-duplicate results based on text similarity.



    Uses simple character overlap check to avoid returning

    overlapping chunks from the same section.

    """

    if len(results) <= 1:

        return results



    deduped: list[RetrievalResult] = [results[0]]



    for result in results[1:]:

        is_duplicate = False

        for existing in deduped:

            # Quick overlap check: if texts share >80% of content

            if existing.document_id == result.document_id:

                overlap = _text_overlap(existing.text, result.text)

                if overlap > similarity_threshold:

                    is_duplicate = True

                    break



        if not is_duplicate:

            deduped.append(result)



    return deduped





def _text_overlap(text_a: str, text_b: str) -> float:

    """Calculate approximate text overlap ratio using set intersection of words."""

    words_a = set(text_a.lower().split())

    words_b = set(text_b.lower().split())



    if not words_a or not words_b:

        return 0.0



    intersection = words_a & words_b

    smaller = min(len(words_a), len(words_b))



    return len(intersection) / smaller if smaller > 0 else 0.0





def apply_recency_boost(

    results: list[RetrievalResult],

    boost_recent_years: int = 2,

    boost_factor: float = 1.1,

) -> list[RetrievalResult]:

    """Boost more recent filings in the ranking.



    Recent filings (within boost_recent_years) get a score multiplier.

    """

    from datetime import datetime, timezone



    now = datetime.now(timezone.utc)



    for result in results:

        if result.fiscal_year:

            years_old = now.year - result.fiscal_year

            if years_old <= boost_recent_years:

                result.similarity *= boost_factor



    results.sort(key=lambda r: r.similarity, reverse=True)

    return results


