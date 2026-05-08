"""Backfill SEC filings — fetch, parse, chunk, and embed for seeded companies.



Usage:

    python scripts/backfill_sec.py --ticker AAPL --max-filings 3

    python scripts/backfill_sec.py --all --max-filings 2

    python scripts/backfill_sec.py --ticker NVDA --filing-types 10-K 10-Q --max-filings 5

"""



import argparse

import asyncio

import logging

import sys

from pathlib import Path



# Ensure project root is on path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))



from apps.ingestion.ingestion.jobs.ingest_pipeline import ingest_company_filings



# Known companies from seed data (ticker → CIK mapping)

SEED_COMPANIES = {

    "AAPL": "320193",

    "MSFT": "789019",

    "NVDA": "1045810",

    "AMZN": "1018724",

    "GOOGL": "1652044",

    "META": "1326801",

    "TSLA": "1318605",

    "JPM": "19617",

    "V": "1403161",

    "JNJ": "200406",

    "UNH": "731766",

    "XOM": "34088",

    "PG": "80424",

    "HD": "354950",

    "CRM": "1108524",

    "SNOW": "1640147",

    "NET": "1477333",

    "DDOG": "1561550",

    "CRWD": "1535527",

    "LLY": "59478",

}



logging.basicConfig(

    level=logging.INFO,

    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",

)

logger = logging.getLogger(__name__)





async def backfill_single(ticker: str, filing_types: list[str], max_filings: int):

    """Backfill filings for a single ticker."""

    logger.info(f"=== Backfilling {ticker} ===")

    result = await ingest_company_filings(

        ticker=ticker,

        filing_types=filing_types,

        max_filings=max_filings,

        db_session=None,  # Runs without DB — demonstrates pipeline works

    )

    logger.info(

        f"{ticker}: {result.successful} success, {result.skipped} skipped, "

        f"{result.failed} failed / {result.total_filings} total"

    )

    for r in result.results:

        status_icon = {"success": "+", "skipped": "~", "failed": "!"}[r.status]

        logger.info(

            f"  [{status_icon}] {r.filing_accession}: "

            f"{r.sections_created} sections, {r.chunks_created} chunks, "

            f"{r.embeddings_generated} embeddings"

            + (f" ERROR: {r.error}" if r.error else "")

        )

    return result





async def main():

    parser = argparse.ArgumentParser(description="Backfill SEC filings for StrataAlpha")

    parser.add_argument("--ticker", type=str, help="Single ticker to backfill")

    parser.add_argument("--all", action="store_true", help="Backfill all seeded companies")

    parser.add_argument(

        "--filing-types",

        nargs="+",

        default=["10-K", "10-Q"],

        help="Filing types to fetch (default: 10-K 10-Q)",

    )

    parser.add_argument(

        "--max-filings", type=int, default=3, help="Max filings per company (default: 3)"

    )



    args = parser.parse_args()



    if not args.ticker and not args.all:

        parser.error("Must specify either --ticker or --all")



    tickers = [args.ticker] if args.ticker else list(SEED_COMPANIES.keys())



    total_success = 0

    total_failed = 0



    for ticker in tickers:

        result = await backfill_single(ticker, args.filing_types, args.max_filings)

        total_success += result.successful

        total_failed += result.failed



    logger.info(f"\n{'='*50}")

    logger.info(

        f"TOTAL: {total_success} filings ingested, {total_failed} failed, "

        f"{len(tickers)} companies processed"

    )





if __name__ == "__main__":

    asyncio.run(main())


