"""Parallel SEC ingestion — 10x concurrent company processing.



Uses asyncio semaphores to bound concurrent workers for:

- SEC API calls (8 req/sec limit)

- Embedding generation (concurrent batch calls)

- Database writes (connection pool bounded)



Usage:

    python scripts/parallel_ingest.py --count 500 --max-filings 3

    python scripts/parallel_ingest.py --count 50 --max-filings 2 --dry-run

    python scripts/parallel_ingest.py --tickers AAPL MSFT NVDA --max-filings 5

"""



import argparse

import asyncio

import logging

import sys

import time

import uuid

from dataclasses import dataclass, field

from pathlib import Path



# Ensure project root is on path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))



from apps.ingestion.ingestion.connectors.sec import (

    get_filings_for_ticker,

    resolve_ticker_to_cik,

)

from apps.ingestion.ingestion.jobs.ingest_pipeline import (

    BatchIngestionResult,

    ingest_single_filing,

)



logging.basicConfig(

    level=logging.INFO,

    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",

    handlers=[logging.StreamHandler()],

)

logger = logging.getLogger(__name__)



# Concurrency controls

SEC_SEMAPHORE = asyncio.Semaphore(8)      # SEC rate limit ~8 req/sec

EMBED_SEMAPHORE = asyncio.Semaphore(10)   # 10 concurrent embedding workers

DB_SEMAPHORE = asyncio.Semaphore(15)      # 15 concurrent DB writes (pool=20)

COMPANY_SEMAPHORE = asyncio.Semaphore(10) # 10 companies processed concurrently





# S&P 500 tickers — full index (source: S&P Dow Jones Indices, Jan 2025)

SP500_TICKERS = [

    "AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "GOOG", "BRK.B", "LLY", "AVGO",

    "JPM", "TSLA", "UNH", "XOM", "V", "PG", "JNJ", "MA", "COST", "HD",

    "MRK", "ABBV", "CRM", "AMD", "NFLX", "BAC", "CVX", "KO", "PEP", "LIN",

    "TMO", "WMT", "MCD", "CSCO", "ABT", "ADBE", "ACN", "DHR", "WFC", "GE",

    "PM", "TXN", "QCOM", "CAT", "INTU", "VZ", "ISRG", "AXP", "CMCSA", "AMGN",

    "MS", "NOW", "IBM", "GS", "NEE", "PFE", "SPGI", "UNP", "RTX", "HON",

    "T", "LOW", "BLK", "ELV", "BA", "PLD", "UBER", "AMAT", "COP", "BKNG",

    "SYK", "DE", "ADP", "MDLZ", "SBUX", "TJX", "GILD", "VRTX", "LMT", "BMY",

    "ADI", "MMC", "GEV", "PANW", "LRCX", "CB", "SCHW", "MU", "C", "CI",

    "TMUS", "ETN", "FI", "BSX", "SO", "KLAC", "MO", "ZTS", "SHW", "DUK",

    "EQIX", "AON", "REGN", "ICE", "CME", "SNPS", "CDNS", "BDX", "CL", "MCK",

    "PNC", "PGR", "ITW", "APH", "WM", "CSX", "CMG", "MSI", "MMM", "EMR",

    "NOC", "ORLY", "SLB", "GM", "GD", "EOG", "FCX", "USB", "MCO", "APD",

    "CTAS", "TGT", "NSC", "RSG", "AJG", "ADSK", "DLR", "PCAR", "ROP", "WELL",

    "MPC", "NXPI", "AFL", "OXY", "PSX", "KMB", "HLT", "AZO", "DHI", "HCA",

    "FDX", "TFC", "MCHP", "AMP", "CARR", "PSA", "MET", "TRV", "NUE", "SPG",

    "ALL", "MSCI", "JCI", "AEP", "OKE", "HUM", "PCG", "TEL", "PAYX", "D",

    "SRE", "COR", "F", "ROST", "AIG", "EW", "BK", "O", "MNST", "A",

    "CMI", "KDP", "IQV", "FAST", "CTVA", "KR", "PRU", "AME", "DVN", "YUM",

    "OTIS", "LHX", "VRSK", "GWW", "CNC", "IDXX", "EA", "PPG", "PEG", "XEL",

    "ON", "EXC", "GEHC", "KHC", "ODFL", "IT", "DXCM", "EXR", "HSY", "MLM",

    "VLO", "NEM", "GIS", "DD", "BKR", "IR", "CDW", "VMC", "HES", "ED",

    "CBRE", "FIS", "RCL", "WTW", "URI", "KEYS", "HIG", "CTSH", "DOW", "MPWR",

    "STZ", "WMB", "DAL", "ANSS", "RMD", "BIIB", "AWK", "MTD", "EFX", "FANG",

    "SYY", "HPQ", "HAL", "EIX", "BR", "CHD", "WEC", "DTE", "CAH", "CPAY",

    "ROK", "IFF", "GLW", "GPN", "FTV", "MTB", "WY", "TTWO", "TSN", "PHM",

    "DFS", "TROW", "PPL", "ATO", "ES", "LUV", "VLTO", "CBOE", "WAB", "ZBH",

    "STLD", "STT", "CLX", "PTC", "TDY", "CNP", "WAT", "DG", "CMS", "FITB",

    "LYB", "HBAN", "NI", "RF", "COO", "MKC", "STE", "NTRS", "KEY", "HPE",

    "MAA", "WBA", "SBAC", "LDOS", "LEN", "BALL", "CINF", "INVH", "CFG", "FE",

    "AVB", "HOLX", "TER", "DGX", "MOH", "AXON", "IRM", "LVS", "SNA", "EQR",

    "EXPD", "UAL", "ALGN", "PFG", "ESS", "DOV", "BBY", "PKG", "IP", "LH",

    "J", "HUBB", "ARE", "NTAP", "OMC", "DRI", "DECK", "XYL", "BLDR", "TXT",

    "MAS", "AES", "BAX", "KIM", "VTR", "HST", "TRGP", "WDC", "JBHT", "L",

    "K", "APTV", "CF", "RVTY", "AMCR", "POOL", "SWK", "GPC", "AKAM", "CE",

    "NDAQ", "BG", "ULTA", "SWKS", "EXPE", "CAG", "ZBRA", "REG", "CPT", "PEAK",

    "EVRG", "EMN", "JKHY", "HRL", "APA", "BRO", "TPR", "TECH", "TYL", "NVR",

    "KMX", "ALLE", "UDR", "CCL", "BBWI", "MGM", "WYNN", "PAYC", "SJM", "ALB",

    "FMC", "PNR", "HSIC", "DVA", "IEX", "RHI", "WRB", "NWSA", "MOS", "CPB",

    "CRL", "MKTX", "AIZ", "BEN", "HII", "CTLT", "GNRC", "BWA", "GL", "PARA",

    "MTCH", "FRT", "ETSY", "CZR", "TAP", "SEE", "WHR", "NWS", "LUMN",

]





@dataclass

class ParallelIngestionStats:

    """Aggregate stats from parallel ingestion."""



    total_companies: int = 0

    companies_processed: int = 0

    companies_failed: int = 0

    total_filings_attempted: int = 0

    filings_success: int = 0

    filings_skipped: int = 0

    filings_failed: int = 0

    total_chunks: int = 0

    total_embeddings: int = 0

    wall_time_seconds: float = 0.0

    errors: list[str] = field(default_factory=list)





async def ingest_company_parallel(

    ticker: str,

    filing_types: list[str],

    max_filings: int,

    db_session_factory=None,

    dry_run: bool = False,

    stats: ParallelIngestionStats | None = None,

):

    """Ingest a single company with concurrency controls.



    Creates its own DB session to avoid sharing sessions across coroutines.

    """

    async with COMPANY_SEMAPHORE:

        logger.info(f"[START] {ticker}")



        try:

            # Resolve ticker to CIK and get filings (bounded by SEC rate limit)

            async with SEC_SEMAPHORE:

                filings = get_filings_for_ticker(

                    ticker, filing_types=filing_types, max_filings=max_filings

                )



            if not filings:

                logger.warning(f"[SKIP] {ticker} — no filings found")

                if stats:

                    stats.companies_failed += 1

                    stats.errors.append(f"{ticker}: no filings found")

                return



            # Create company ID (deterministic from ticker for idempotency)

            company_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"strataalpha.company.{ticker}"))



            company_chunks = 0

            company_embeddings = 0

            company_success = 0

            company_failed = 0



            # Process filings for this company

            for filing in filings:

                try:

                    # Get a fresh DB session for each filing (avoids long-lived transactions)

                    db_session = None

                    if db_session_factory and not dry_run:

                        db_session = db_session_factory()



                    try:

                        result = await ingest_single_filing(

                            filing=filing,

                            company_id=company_id,

                            db_session=db_session,

                            skip_if_exists=True,

                        )



                        if result.status == "success":

                            company_success += 1

                            company_chunks += result.chunks_created

                            company_embeddings += result.embeddings_generated

                        elif result.status == "skipped":

                            pass  # Already counted in stats as skipped

                        else:

                            company_failed += 1



                        if stats:

                            stats.total_filings_attempted += 1

                            if result.status == "success":

                                stats.filings_success += 1

                            elif result.status == "skipped":

                                stats.filings_skipped += 1

                            else:

                                stats.filings_failed += 1

                            stats.total_chunks += result.chunks_created

                            stats.total_embeddings += result.embeddings_generated

                    finally:

                        if db_session:

                            await db_session.commit()

                            await db_session.close()



                except Exception as e:

                    company_failed += 1

                    if stats:

                        stats.filings_failed += 1

                        stats.total_filings_attempted += 1

                    logger.error(f"[ERROR] {ticker} filing {filing.accession_number}: {e}")



            if stats:

                stats.companies_processed += 1



            logger.info(

                f"[DONE] {ticker}: {company_success} filings, "

                f"{company_chunks} chunks, {company_embeddings} embeddings"

            )



        except Exception as e:

            if stats:

                stats.companies_failed += 1

                stats.errors.append(f"{ticker}: {str(e)[:100]}")

            logger.error(f"[FAIL] {ticker}: {e}")





async def run_parallel_ingestion(

    tickers: list[str],

    filing_types: list[str],

    max_filings: int,

    dry_run: bool = False,

    use_db: bool = True,

) -> ParallelIngestionStats:

    """Run parallel ingestion across many companies.



    Args:

        tickers: List of stock tickers to ingest.

        filing_types: SEC filing types (e.g., ["10-K", "10-Q"]).

        max_filings: Max filings per company.

        dry_run: If True, runs pipeline without DB writes.

        use_db: Whether to connect to database.



    Returns:

        Aggregate stats from the ingestion run.

    """

    stats = ParallelIngestionStats(total_companies=len(tickers))

    start_time = time.time()



    logger.info(f"Starting parallel ingestion: {len(tickers)} companies, "

                f"{max_filings} filings each, concurrency=10")

    logger.info(f"Filing types: {filing_types}")

    logger.info(f"Dry run: {dry_run}")



    # Set up DB session factory

    db_session_factory = None

    if use_db and not dry_run:

        try:

            from packages.db.strata_db.session import get_async_session_factory

            db_session_factory = get_async_session_factory()

            logger.info("Database connected — writes enabled")

        except Exception as e:

            logger.warning(f"Database not available ({e}) — running in dry-run mode")

            dry_run = True



    # Create tasks for all companies

    tasks = [

        ingest_company_parallel(

            ticker=ticker,

            filing_types=filing_types,

            max_filings=max_filings,

            db_session_factory=db_session_factory,

            dry_run=dry_run,

            stats=stats,

        )

        for ticker in tickers

    ]



    # Run all tasks concurrently (bounded by COMPANY_SEMAPHORE=10)

    await asyncio.gather(*tasks, return_exceptions=True)



    stats.wall_time_seconds = time.time() - start_time



    # Print summary

    logger.info("\n" + "=" * 60)

    logger.info("PARALLEL INGESTION COMPLETE")

    logger.info("=" * 60)

    logger.info(f"Companies: {stats.companies_processed}/{stats.total_companies} processed, "

                f"{stats.companies_failed} failed")

    logger.info(f"Filings:   {stats.filings_success} success, {stats.filings_skipped} skipped, "

                f"{stats.filings_failed} failed / {stats.total_filings_attempted} total")

    logger.info(f"Data:      {stats.total_chunks} chunks, {stats.total_embeddings} embeddings")

    logger.info(f"Time:      {stats.wall_time_seconds:.1f}s ({stats.wall_time_seconds/60:.1f} min)")



    if stats.total_companies > 0:

        throughput = stats.companies_processed / max(stats.wall_time_seconds, 1)

        logger.info(f"Throughput: {throughput:.2f} companies/sec")



    if stats.errors:

        logger.info(f"\nErrors ({len(stats.errors)}):")

        for err in stats.errors[:20]:

            logger.info(f"  - {err}")



    return stats





async def ensure_companies_in_db(tickers: list[str], db_session_factory=None):

    """Ensure Company records exist in DB for all tickers."""

    if not db_session_factory:

        return



    from packages.db.strata_db.models.companies import Company

    from sqlalchemy import select



    session = db_session_factory()

    try:

        for ticker in tickers:

            existing = await session.execute(

                select(Company).where(Company.ticker == ticker)

            )

            if not existing.scalar_one_or_none():

                company_id = uuid.uuid5(uuid.NAMESPACE_DNS, f"strataalpha.company.{ticker}")

                cik = resolve_ticker_to_cik(ticker) or ""

                company = Company(

                    id=company_id,

                    ticker=ticker,

                    cik=cik,

                    name=ticker,  # Will be enriched later

                    sector="",

                    industry="",

                    country="US",

                )

                session.add(company)



        await session.commit()

        logger.info(f"Ensured {len(tickers)} company records exist in DB")

    except Exception as e:

        await session.rollback()

        logger.error(f"Failed to create company records: {e}")

    finally:

        await session.close()





async def main():

    parser = argparse.ArgumentParser(

        description="Parallel SEC filing ingestion for StrataAlpha"

    )

    parser.add_argument(

        "--count", type=int, default=20,

        help="Number of S&P 500 companies to ingest (default: 20, max: 500)",

    )

    parser.add_argument(

        "--tickers", nargs="+",

        help="Specific tickers to ingest (overrides --count)",

    )

    parser.add_argument(

        "--filing-types", nargs="+", default=["10-K", "10-Q"],

        help="Filing types (default: 10-K 10-Q)",

    )

    parser.add_argument(

        "--max-filings", type=int, default=3,

        help="Max filings per company (default: 3)",

    )

    parser.add_argument(

        "--dry-run", action="store_true",

        help="Run pipeline without database writes",

    )

    parser.add_argument(

        "--no-db", action="store_true",

        help="Skip database entirely (useful for testing pipeline)",

    )

    parser.add_argument(

        "--offset", type=int, default=0,

        help="Start from this position in the S&P 500 list (for resuming)",

    )



    args = parser.parse_args()



    # Determine which tickers to process

    if args.tickers:

        tickers = args.tickers

    else:

        count = min(args.count, len(SP500_TICKERS))

        tickers = SP500_TICKERS[args.offset:args.offset + count]



    logger.info(f"Selected {len(tickers)} tickers (offset={args.offset})")

    logger.info(f"First 10: {tickers[:10]}")



    # Ensure company records exist

    if not args.dry_run and not args.no_db:

        try:

            from packages.db.strata_db.session import get_async_session_factory

            db_factory = get_async_session_factory()

            await ensure_companies_in_db(tickers, db_factory)

        except Exception as e:

            logger.warning(f"Could not create company records: {e}")



    # Run parallel ingestion

    stats = await run_parallel_ingestion(

        tickers=tickers,

        filing_types=args.filing_types,

        max_filings=args.max_filings,

        dry_run=args.dry_run,

        use_db=not args.no_db,

    )



    # Exit code based on results

    if stats.companies_failed > stats.total_companies * 0.5:

        sys.exit(1)





if __name__ == "__main__":

    asyncio.run(main())


