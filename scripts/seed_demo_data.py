"""Seed demo data for local development — 20 US equities across sectors."""



import sys

from pathlib import Path



sys.path.insert(0, str(Path(__file__).resolve().parents[1]))



from sqlalchemy import text

from packages.db.strata_db.session import get_sync_engine, get_sync_session_factory

from packages.db.strata_db.base import Base

from packages.db.strata_db.models import (

    AppUser,

    Organization,

    OrganizationMembership,

    Company,

    KpiDefinition,

)



# 20 well-known US equities spanning sectors

SEED_COMPANIES = [

    {"ticker": "AAPL", "name": "Apple Inc.", "cik": "0000320193", "sector": "Technology", "industry": "Consumer Electronics", "country": "US", "primary_exchange": "NASDAQ"},

    {"ticker": "MSFT", "name": "Microsoft Corporation", "cik": "0000789019", "sector": "Technology", "industry": "Software - Infrastructure", "country": "US", "primary_exchange": "NASDAQ"},

    {"ticker": "NVDA", "name": "NVIDIA Corporation", "cik": "0001045810", "sector": "Technology", "industry": "Semiconductors", "country": "US", "primary_exchange": "NASDAQ"},

    {"ticker": "AMZN", "name": "Amazon.com Inc.", "cik": "0001018724", "sector": "Consumer Cyclical", "industry": "Internet Retail", "country": "US", "primary_exchange": "NASDAQ"},

    {"ticker": "GOOGL", "name": "Alphabet Inc.", "cik": "0001652044", "sector": "Communication Services", "industry": "Internet Content & Information", "country": "US", "primary_exchange": "NASDAQ"},

    {"ticker": "META", "name": "Meta Platforms Inc.", "cik": "0001326801", "sector": "Communication Services", "industry": "Internet Content & Information", "country": "US", "primary_exchange": "NASDAQ"},

    {"ticker": "TSLA", "name": "Tesla Inc.", "cik": "0001318605", "sector": "Consumer Cyclical", "industry": "Auto Manufacturers", "country": "US", "primary_exchange": "NASDAQ"},

    {"ticker": "JPM", "name": "JPMorgan Chase & Co.", "cik": "0000019617", "sector": "Financial Services", "industry": "Banks - Diversified", "country": "US", "primary_exchange": "NYSE"},

    {"ticker": "V", "name": "Visa Inc.", "cik": "0001403161", "sector": "Financial Services", "industry": "Credit Services", "country": "US", "primary_exchange": "NYSE"},

    {"ticker": "JNJ", "name": "Johnson & Johnson", "cik": "0000200406", "sector": "Healthcare", "industry": "Drug Manufacturers - General", "country": "US", "primary_exchange": "NYSE"},

    {"ticker": "UNH", "name": "UnitedHealth Group Inc.", "cik": "0000731766", "sector": "Healthcare", "industry": "Healthcare Plans", "country": "US", "primary_exchange": "NYSE"},

    {"ticker": "XOM", "name": "Exxon Mobil Corporation", "cik": "0000034088", "sector": "Energy", "industry": "Oil & Gas Integrated", "country": "US", "primary_exchange": "NYSE"},

    {"ticker": "PG", "name": "Procter & Gamble Co.", "cik": "0000080424", "sector": "Consumer Defensive", "industry": "Household & Personal Products", "country": "US", "primary_exchange": "NYSE"},

    {"ticker": "HD", "name": "The Home Depot Inc.", "cik": "0000354950", "sector": "Consumer Cyclical", "industry": "Home Improvement Retail", "country": "US", "primary_exchange": "NYSE"},

    {"ticker": "CRM", "name": "Salesforce Inc.", "cik": "0001108524", "sector": "Technology", "industry": "Software - Application", "country": "US", "primary_exchange": "NYSE"},

    {"ticker": "SNOW", "name": "Snowflake Inc.", "cik": "0001640147", "sector": "Technology", "industry": "Software - Application", "country": "US", "primary_exchange": "NYSE"},

    {"ticker": "NET", "name": "Cloudflare Inc.", "cik": "0001477333", "sector": "Technology", "industry": "Software - Infrastructure", "country": "US", "primary_exchange": "NYSE"},

    {"ticker": "DDOG", "name": "Datadog Inc.", "cik": "0001561550", "sector": "Technology", "industry": "Software - Application", "country": "US", "primary_exchange": "NASDAQ"},

    {"ticker": "CRWD", "name": "CrowdStrike Holdings Inc.", "cik": "0001535527", "sector": "Technology", "industry": "Software - Infrastructure", "country": "US", "primary_exchange": "NASDAQ"},

    {"ticker": "LLY", "name": "Eli Lilly and Company", "cik": "0000059478", "sector": "Healthcare", "industry": "Drug Manufacturers - General", "country": "US", "primary_exchange": "NYSE"},

]



# Core KPI definitions for equity research

SEED_KPIS = [

    {"name": "revenue", "display_name": "Revenue", "category": "income_statement", "unit": "USD"},

    {"name": "revenue_growth_yoy", "display_name": "Revenue Growth (YoY)", "category": "growth", "unit": "percent"},

    {"name": "gross_margin", "display_name": "Gross Margin", "category": "profitability", "unit": "percent"},

    {"name": "operating_margin", "display_name": "Operating Margin", "category": "profitability", "unit": "percent"},

    {"name": "net_income", "display_name": "Net Income", "category": "income_statement", "unit": "USD"},

    {"name": "eps_diluted", "display_name": "EPS (Diluted)", "category": "per_share", "unit": "USD"},

    {"name": "free_cash_flow", "display_name": "Free Cash Flow", "category": "cash_flow", "unit": "USD"},

    {"name": "ebitda", "display_name": "EBITDA", "category": "profitability", "unit": "USD"},

    {"name": "ebitda_margin", "display_name": "EBITDA Margin", "category": "profitability", "unit": "percent"},

    {"name": "net_retention_rate", "display_name": "Net Revenue Retention", "category": "saas_metrics", "unit": "percent"},

    {"name": "rule_of_40", "display_name": "Rule of 40", "category": "saas_metrics", "unit": "percent"},

    {"name": "sbc_pct_revenue", "display_name": "SBC % of Revenue", "category": "compensation", "unit": "percent"},

    {"name": "debt_to_equity", "display_name": "Debt-to-Equity Ratio", "category": "balance_sheet", "unit": "ratio"},

    {"name": "return_on_equity", "display_name": "Return on Equity", "category": "returns", "unit": "percent"},

    {"name": "pe_ratio", "display_name": "P/E Ratio", "category": "valuation", "unit": "ratio"},

    {"name": "ev_to_revenue", "display_name": "EV/Revenue", "category": "valuation", "unit": "ratio"},

]





def seed():

    """Create tables and insert demo data. Idempotent — skips existing records."""

    engine = get_sync_engine()



    # Create all tables (for dev; in prod, use alembic migrate)

    Base.metadata.create_all(engine)



    SessionLocal = get_sync_session_factory()

    with SessionLocal() as session:

        # Create extensions (ignore if already exist)

        for ext in ["uuid-ossp", "vector", "pg_trgm", "unaccent"]:

            try:

                session.execute(text(f'CREATE EXTENSION IF NOT EXISTS "{ext}"'))

            except Exception:

                pass

        session.commit()



        # Seed user

        existing_user = session.query(AppUser).filter_by(email="madhmitt@visa.com").first()

        if not existing_user:

            user = AppUser(email="madhmitt@visa.com", full_name="Madhav Mittal", role="admin")

            session.add(user)

            session.flush()



            org = Organization(name="StrataAlpha Dev", slug="strataalpha-dev")

            session.add(org)

            session.flush()



            membership = OrganizationMembership(

                organization_id=org.id, user_id=user.id, role="admin"

            )

            session.add(membership)

            print("Created user + organization.")

        else:

            print("User already exists, skipping.")



        # Seed companies

        existing_tickers = {

            c.ticker for c in session.query(Company.ticker).all() if c.ticker

        }

        new_companies = [

            Company(**c) for c in SEED_COMPANIES if c["ticker"] not in existing_tickers

        ]

        if new_companies:

            session.add_all(new_companies)

            print(f"Seeded {len(new_companies)} companies.")

        else:

            print("All companies already exist, skipping.")



        # Seed KPI definitions

        existing_kpis = {k.name for k in session.query(KpiDefinition.name).all()}

        new_kpis = [

            KpiDefinition(**k) for k in SEED_KPIS if k["name"] not in existing_kpis

        ]

        if new_kpis:

            session.add_all(new_kpis)

            print(f"Seeded {len(new_kpis)} KPI definitions.")

        else:

            print("All KPIs already exist, skipping.")



        session.commit()

        print("Seed complete.")





if __name__ == "__main__":

    seed()


