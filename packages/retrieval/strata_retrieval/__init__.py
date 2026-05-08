"""StrataAlpha retrieval package — hybrid search over financial documents."""



from packages.retrieval.strata_retrieval.hybrid_search import (

    RetrievalFilter,

    RetrievalResult,

    SearchResponse,

    hybrid_search,

    search_by_keyword_only,

)

from packages.retrieval.strata_retrieval.filters import (

    filters_from_thesis_schema,

    filters_from_search_params,

)

from packages.retrieval.strata_retrieval.citations import (

    Citation,

    build_citations,

    format_citations_for_prompt,

)



__all__ = [

    "RetrievalFilter",

    "RetrievalResult",

    "SearchResponse",

    "hybrid_search",

    "search_by_keyword_only",

    "filters_from_thesis_schema",

    "filters_from_search_params",

    "Citation",

    "build_citations",

    "format_citations_for_prompt",

]


