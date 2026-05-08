"""SEC EDGAR connector — fetch filings for companies by CIK or ticker.



Uses the SEC EDGAR submissions API to list filings, then downloads

primary documents. Respects rate limits (10 req/sec with proper User-Agent).

"""



import hashlib

import logging

import os

import time

from dataclasses import dataclass

from pathlib import Path



import httpx

from dotenv import load_dotenv



# Load .env for SSL_CERT_FILE

_env_path = Path(__file__).resolve().parents[5] / ".env"

load_dotenv(_env_path, override=False)



logger = logging.getLogger(__name__)



SEC_BASE_URL = "https://www.sec.gov"

SEC_SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"

SEC_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"



# Must set a User-Agent per SEC rules

SEC_USER_AGENT = "StrataAlpha Research madhmitt@visa.com"



# Rate limiting: SEC asks for max 10 requests/second

_last_request_time: float = 0.0

MIN_REQUEST_INTERVAL = 0.12  # ~8 req/s to be safe





@dataclass

class FilingMetadata:

    """Metadata about a single SEC filing."""



    cik: str

    accession_number: str

    filing_type: str

    filing_date: str

    primary_document: str

    primary_doc_description: str = ""

    company_name: str = ""

    ticker: str = ""

    url: str = ""

    period_of_report: str = ""

    fiscal_year: int | None = None

    fiscal_quarter: int | None = None





@dataclass

class FilingContent:

    """Downloaded filing content."""



    metadata: FilingMetadata

    html_content: str = ""

    checksum: str = ""





def _rate_limit():

    """Enforce rate limiting for SEC requests."""

    global _last_request_time

    now = time.time()

    elapsed = now - _last_request_time

    if elapsed < MIN_REQUEST_INTERVAL:

        time.sleep(MIN_REQUEST_INTERVAL - elapsed)

    _last_request_time = time.time()





def _get_ssl_verify():

    """Get SSL verification setting.



    Corporate networks (Visa) may intercept SSL with their own CA.

    If the corporate CA bundle doesn't include public CAs (like SEC.gov),

    we fall back to verify=False for public government endpoints.

    A proper fix is to merge the Visa CA into the system cert bundle.

    """

    # For SEC (public government data), if corporate proxy intercepts:

    if os.getenv("SEC_SKIP_SSL_VERIFY", "").lower() in ("1", "true", "yes"):

        return False



    ca_bundle = os.getenv("SSL_CERT_FILE") or os.getenv("REQUESTS_CA_BUNDLE")

    if ca_bundle and os.path.isfile(ca_bundle):

        return ca_bundle



    # Default: disable verification for SEC endpoints behind corporate proxy

    # SEC is a public US government endpoint — data is not sensitive

    return False





def _make_client() -> httpx.Client:

    """Create an httpx client with proper headers for SEC."""

    return httpx.Client(

        headers={

            "User-Agent": SEC_USER_AGENT,

            "Accept-Encoding": "gzip, deflate",

        },

        timeout=30.0,

        follow_redirects=True,

        verify=_get_ssl_verify(),

    )





def _pad_cik(cik: str) -> str:

    """Pad CIK to 10 digits as SEC expects."""

    return cik.zfill(10)





def _accession_to_path(accession: str) -> str:

    """Convert accession number to URL path format (dashes removed)."""

    return accession.replace("-", "")





def resolve_ticker_to_cik(ticker: str) -> str | None:

    """Resolve a stock ticker to SEC CIK number.



    Uses SEC's company_tickers.json endpoint.

    """

    _rate_limit()

    with _make_client() as client:

        response = client.get(SEC_TICKERS_URL)

        response.raise_for_status()

        data = response.json()



    ticker_upper = ticker.upper()

    for entry in data.values():

        if entry.get("ticker", "").upper() == ticker_upper:

            return str(entry.get("cik_str", ""))



    return None





def get_company_filings(

    cik: str,

    filing_types: list[str] | None = None,

    max_filings: int = 20,

) -> list[FilingMetadata]:

    """Fetch filing index for a company from SEC EDGAR.



    Args:

        cik: Company CIK number (will be zero-padded).

        filing_types: List of filing types to fetch. Defaults to 10-K, 10-Q.

        max_filings: Maximum number of filings to return.



    Returns:

        List of FilingMetadata objects.

    """

    if filing_types is None:

        filing_types = ["10-K", "10-Q"]



    padded_cik = _pad_cik(cik)

    url = SEC_SUBMISSIONS_URL.format(cik=padded_cik)



    _rate_limit()

    with _make_client() as client:

        response = client.get(url)

        response.raise_for_status()

        data = response.json()



    company_name = data.get("name", "")

    tickers = data.get("tickers", [])

    ticker = tickers[0] if tickers else ""



    recent = data.get("filings", {}).get("recent", {})

    forms = recent.get("form", [])

    accession_numbers = recent.get("accessionNumber", [])

    filing_dates = recent.get("filingDate", [])

    primary_documents = recent.get("primaryDocument", [])

    primary_doc_descriptions = recent.get("primaryDocDescription", [])

    report_dates = recent.get("reportDate", [])



    filings: list[FilingMetadata] = []



    for i in range(len(forms)):

        form = forms[i]

        if form not in filing_types:

            continue



        accession = accession_numbers[i]

        accession_no_dash = _accession_to_path(accession)

        primary_doc = primary_documents[i] if i < len(primary_documents) else ""



        filing = FilingMetadata(

            cik=cik,

            accession_number=accession,

            filing_type=form,

            filing_date=filing_dates[i] if i < len(filing_dates) else "",

            primary_document=primary_doc,

            primary_doc_description=(

                primary_doc_descriptions[i] if i < len(primary_doc_descriptions) else ""

            ),

            company_name=company_name,

            ticker=ticker,

            period_of_report=report_dates[i] if i < len(report_dates) else "",

            url=f"{SEC_BASE_URL}/Archives/edgar/data/{cik}/{accession_no_dash}/{primary_doc}",

        )



        # Derive fiscal year/quarter

        if form == "10-K" and filing.period_of_report:

            filing.fiscal_year = int(filing.period_of_report[:4])

        elif form == "10-Q" and filing.period_of_report:

            filing.fiscal_year = int(filing.period_of_report[:4])

            month = int(filing.period_of_report[5:7])

            filing.fiscal_quarter = (month - 1) // 3 + 1



        filings.append(filing)

        if len(filings) >= max_filings:

            break



    logger.info(f"Found {len(filings)} filings for CIK {cik} ({company_name})")

    return filings





def download_filing(filing: FilingMetadata) -> FilingContent:

    """Download the full HTML of a filing.



    Args:

        filing: Filing metadata with URL.



    Returns:

        FilingContent with raw HTML.

    """

    if not filing.url:

        raise ValueError(f"No URL for filing {filing.accession_number}")



    _rate_limit()

    with _make_client() as client:

        response = client.get(filing.url)

        response.raise_for_status()

        content = response.text



    checksum = hashlib.sha256(content.encode()).hexdigest()



    return FilingContent(

        metadata=filing,

        html_content=content,

        checksum=checksum,

    )





def get_filings_for_ticker(

    ticker: str,

    filing_types: list[str] | None = None,

    max_filings: int = 10,

) -> list[FilingMetadata]:

    """Convenience: resolve ticker to CIK, then fetch filings.



    Args:

        ticker: Stock ticker (e.g., "AAPL").

        filing_types: Desired filing types.

        max_filings: Max filings to return.



    Returns:

        List of FilingMetadata.

    """

    cik = resolve_ticker_to_cik(ticker)

    if not cik:

        logger.warning(f"Could not resolve ticker '{ticker}' to CIK")

        return []



    return get_company_filings(cik, filing_types=filing_types, max_filings=max_filings)


