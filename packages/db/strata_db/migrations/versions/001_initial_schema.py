"""Initial schema — all tables for StrataAlpha.



Revision ID: 001_initial

Revises:

Create Date: 2025-01-15 00:00:00.000000

"""



from typing import Sequence, Union



import sqlalchemy as sa

from sqlalchemy.dialects import postgresql



from alembic import op



# revision identifiers, used by Alembic.

revision: str = "001_initial"

down_revision: Union[str, None] = None

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None





def upgrade() -> None:

    # Create enums via raw SQL to avoid double-creation issues

    op.execute("CREATE TYPE document_source AS ENUM ('sec', 'ir', 'transcript_vendor', 'news_api', 'user_upload', 'market_data_vendor')")

    op.execute("CREATE TYPE document_type AS ENUM ('ten_k', 'ten_q', 'eight_k', 'proxy', 'annual_report', 'press_release', 'investor_presentation', 'earnings_transcript', 'conference_transcript', 'news_article', 'research_note', 'portfolio_file')")

    op.execute("CREATE TYPE section_label AS ENUM ('overview', 'business', 'mda', 'risk_factors', 'financial_statements', 'footnotes', 'guidance', 'liquidity', 'capital_allocation', 'management_commentary', 'q_and_a', 'esg', 'legal', 'other')")

    op.execute("CREATE TYPE workflow_status AS ENUM ('queued', 'running', 'completed', 'failed', 'cancelled')")

    op.execute("CREATE TYPE agent_status AS ENUM ('queued', 'running', 'completed', 'failed', 'skipped')")

    op.execute("CREATE TYPE evidence_role AS ENUM ('pro', 'contra', 'neutral')")

    op.execute("CREATE TYPE decision_label AS ENUM ('buy', 'watch', 'defer', 'trim', 'exit', 'add')")

    op.execute("CREATE TYPE portfolio_benchmark_type AS ENUM ('index', 'custom_portfolio', 'screen_universe')")



    # =========================================================================

    # USERS & ORGS

    # =========================================================================

    op.create_table(

        "app_user",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("email", sa.Text(), nullable=False, unique=True),

        sa.Column("full_name", sa.Text()),

        sa.Column("role", sa.String(50), nullable=False, server_default="analyst"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    op.create_table(

        "organization",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("name", sa.Text(), nullable=False),

        sa.Column("slug", sa.Text(), nullable=False, unique=True),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    op.create_table(

        "organization_membership",

        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organization.id", ondelete="CASCADE"), primary_key=True),

        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("app_user.id", ondelete="CASCADE"), primary_key=True),

        sa.Column("role", sa.String(50), nullable=False, server_default="member"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

        sa.UniqueConstraint("organization_id", "user_id"),

    )



    # =========================================================================

    # COMPANIES & MARKET DATA

    # =========================================================================

    op.create_table(

        "company",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("ticker", sa.Text()),

        sa.Column("cik", sa.Text()),

        sa.Column("isin", sa.Text()),

        sa.Column("lei", sa.Text()),

        sa.Column("name", sa.Text(), nullable=False),

        sa.Column("sector", sa.Text()),

        sa.Column("industry", sa.Text()),

        sa.Column("country", sa.Text()),

        sa.Column("primary_exchange", sa.Text()),

        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )

    op.create_index("idx_company_ticker", "company", ["ticker"])

    op.create_index("idx_company_cik", "company", ["cik"])



    op.create_table(

        "daily_price",

        sa.Column("company_id", postgresql.UUID(as_uuid=True), primary_key=True),

        sa.Column("price_date", sa.Date(), primary_key=True),

        sa.Column("open", sa.Numeric()),

        sa.Column("high", sa.Numeric()),

        sa.Column("low", sa.Numeric()),

        sa.Column("close", sa.Numeric()),

        sa.Column("adjusted_close", sa.Numeric()),

        sa.Column("volume", sa.BigInteger()),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

    )

    op.create_index("idx_daily_price_date", "daily_price", ["price_date"])



    # =========================================================================

    # DOCUMENTS

    # =========================================================================

    op.create_table(

        "document",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("company_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("company.id", ondelete="SET NULL")),

        sa.Column("source", postgresql.ENUM(name="document_source", create_type=False), nullable=False),

        sa.Column("doc_type", postgresql.ENUM(name="document_type", create_type=False), nullable=False),

        sa.Column("title", sa.Text()),

        sa.Column("external_id", sa.Text()),

        sa.Column("url", sa.Text()),

        sa.Column("published_at", sa.DateTime(timezone=True)),

        sa.Column("fiscal_year", sa.Integer()),

        sa.Column("fiscal_quarter", sa.Integer()),

        sa.Column("filing_date", sa.Date()),

        sa.Column("event_date", sa.Date()),

        sa.Column("language", sa.Text(), nullable=False, server_default="en"),

        sa.Column("raw_blob_path", sa.Text()),

        sa.Column("parsed_blob_path", sa.Text()),

        sa.Column("checksum", sa.Text()),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )

    op.create_index("idx_document_company_type_date", "document", ["company_id", "doc_type", "published_at"])

    op.create_index("idx_document_metadata_gin", "document", ["metadata"], postgresql_using="gin")



    op.create_table(

        "document_section",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("document.id", ondelete="CASCADE"), nullable=False),

        sa.Column("parent_section_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("document_section.id", ondelete="SET NULL")),

        sa.Column("label", postgresql.ENUM(name="section_label", create_type=False), nullable=False, server_default="other"),

        sa.Column("title", sa.Text()),

        sa.Column("section_order", sa.Integer(), nullable=False),

        sa.Column("page_start", sa.Integer()),

        sa.Column("page_end", sa.Integer()),

        sa.Column("char_start", sa.Integer()),

        sa.Column("char_end", sa.Integer()),

        sa.Column("text", sa.Text(), nullable=False),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )

    op.create_index("idx_document_section_doc_order", "document_section", ["document_id", "section_order"])

    op.create_index("idx_document_section_label", "document_section", ["label"])



    op.create_table(

        "document_chunk",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("document.id", ondelete="CASCADE"), nullable=False),

        sa.Column("section_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("document_section.id", ondelete="SET NULL")),

        sa.Column("chunk_order", sa.Integer(), nullable=False),

        sa.Column("text", sa.Text(), nullable=False),

        sa.Column("token_count", sa.Integer()),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )

    op.create_index("idx_document_chunk_doc_order", "document_chunk", ["document_id", "chunk_order"])

    op.create_index("idx_document_chunk_metadata_gin", "document_chunk", ["metadata"], postgresql_using="gin")



    # Add vector column using raw SQL (pgvector extension required)

    op.execute("ALTER TABLE document_chunk ADD COLUMN embedding vector(1536)")



    # Create HNSW index for fast similarity search

    op.execute("""

        CREATE INDEX idx_document_chunk_embedding_hnsw

        ON document_chunk

        USING hnsw (embedding vector_cosine_ops)

        WITH (m = 16, ef_construction = 200)

    """)



    # Add full-text search vector column

    op.execute("ALTER TABLE document_chunk ADD COLUMN tsv tsvector")

    op.execute("""

        CREATE INDEX idx_document_chunk_tsv

        ON document_chunk

        USING gin (tsv)

    """)

    # Auto-update tsv on insert/update

    op.execute("""

        CREATE OR REPLACE FUNCTION update_chunk_tsv()

        RETURNS TRIGGER AS $$

        BEGIN

            NEW.tsv := to_tsvector('english', COALESCE(NEW.text, ''));

            RETURN NEW;

        END;

        $$ LANGUAGE plpgsql

    """)

    op.execute("""

        CREATE TRIGGER trg_document_chunk_tsv

        BEFORE INSERT OR UPDATE OF text ON document_chunk

        FOR EACH ROW EXECUTE FUNCTION update_chunk_tsv()

    """)



    # =========================================================================

    # THESES

    # =========================================================================

    op.create_table(

        "thesis",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("app_user.id", ondelete="SET NULL")),

        sa.Column("title", sa.Text(), nullable=False),

        sa.Column("raw_text", sa.Text(), nullable=False),

        sa.Column("horizon", sa.Text()),

        sa.Column("status", sa.String(50), nullable=False, server_default="draft"),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    op.create_table(

        "thesis_schema",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("thesis_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("thesis.id", ondelete="CASCADE"), nullable=False),

        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),

        sa.Column("entities", postgresql.JSONB(), nullable=False, server_default="[]"),

        sa.Column("kpi_conditions", postgresql.JSONB(), nullable=False, server_default="[]"),

        sa.Column("risk_flags", postgresql.JSONB(), nullable=False, server_default="[]"),

        sa.Column("themes", postgresql.JSONB(), nullable=False, server_default="[]"),

        sa.Column("universe_filter", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    op.create_table(

        "screen_definition",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("thesis_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("thesis.id", ondelete="CASCADE"), nullable=False),

        sa.Column("label", sa.Text(), nullable=False),

        sa.Column("logic", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    op.create_table(

        "thesis_run",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("thesis_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("thesis.id", ondelete="CASCADE"), nullable=False),

        sa.Column("status", postgresql.ENUM(name="workflow_status", create_type=False), nullable=False, server_default="queued"),

        sa.Column("started_at", sa.DateTime(timezone=True)),

        sa.Column("ended_at", sa.DateTime(timezone=True)),

        sa.Column("result_summary", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("error", sa.Text()),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    op.create_table(

        "evidence_item",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("thesis_run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("thesis_run.id", ondelete="CASCADE"), nullable=False),

        sa.Column("chunk_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("document_chunk.id", ondelete="SET NULL")),

        sa.Column("company_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("company.id", ondelete="SET NULL")),

        sa.Column("role", postgresql.ENUM(name="evidence_role", create_type=False), nullable=False),

        sa.Column("claim", sa.Text()),

        sa.Column("theme", sa.Text()),

        sa.Column("score", sa.Numeric()),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    # =========================================================================

    # KPIs

    # =========================================================================

    op.create_table(

        "kpi_definition",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("name", sa.Text(), nullable=False, unique=True),

        sa.Column("category", sa.Text()),

        sa.Column("unit", sa.Text()),

        sa.Column("description", sa.Text()),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    op.create_table(

        "company_kpi_observation",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("company_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("company.id", ondelete="CASCADE"), nullable=False),

        sa.Column("kpi_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("kpi_definition.id", ondelete="CASCADE"), nullable=False),

        sa.Column("fiscal_year", sa.Integer(), nullable=False),

        sa.Column("fiscal_quarter", sa.Integer()),

        sa.Column("value", sa.Numeric()),

        sa.Column("source_document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("document.id", ondelete="SET NULL")),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    # =========================================================================

    # PORTFOLIOS

    # =========================================================================

    op.create_table(

        "portfolio",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("app_user.id", ondelete="SET NULL")),

        sa.Column("name", sa.Text(), nullable=False),

        sa.Column("description", sa.Text()),

        sa.Column("as_of_date", sa.Date()),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    op.create_table(

        "portfolio_position",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("portfolio_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("portfolio.id", ondelete="CASCADE"), nullable=False),

        sa.Column("company_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("company.id", ondelete="SET NULL")),

        sa.Column("ticker", sa.Text()),

        sa.Column("weight", sa.Numeric(), nullable=False),

        sa.Column("shares", sa.Numeric()),

        sa.Column("market_value", sa.Numeric()),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

    )



    op.create_table(

        "portfolio_benchmark",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("portfolio_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("portfolio.id", ondelete="CASCADE"), nullable=False),

        sa.Column("benchmark_type", postgresql.ENUM(name="portfolio_benchmark_type", create_type=False), nullable=False),

        sa.Column("name", sa.Text(), nullable=False),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

    )



    # =========================================================================

    # MEMOS

    # =========================================================================

    op.create_table(

        "memo",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("thesis_run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("thesis_run.id", ondelete="SET NULL")),

        sa.Column("title", sa.Text(), nullable=False),

        sa.Column("content_markdown", sa.Text(), nullable=False),

        sa.Column("output_style", sa.String(50), nullable=False, server_default="standard"),

        sa.Column("model_name", sa.Text()),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    op.create_table(

        "memo_citation",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("memo_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("memo.id", ondelete="CASCADE"), nullable=False),

        sa.Column("evidence_item_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("evidence_item.id", ondelete="SET NULL")),

        sa.Column("chunk_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("document_chunk.id", ondelete="SET NULL")),

        sa.Column("citation_index", sa.Integer(), nullable=False),

        sa.Column("quoted_text", sa.Text()),

    )



    op.create_table(

        "investment_decision",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("memo_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("memo.id", ondelete="CASCADE"), nullable=False),

        sa.Column("company_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("company.id", ondelete="SET NULL")),

        sa.Column("label", postgresql.ENUM(name="decision_label", create_type=False), nullable=False),

        sa.Column("confidence", sa.Numeric()),

        sa.Column("rationale", sa.Text()),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    # =========================================================================

    # WORKFLOWS & AUDIT

    # =========================================================================

    op.create_table(

        "workflow_run",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("thesis_run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("thesis_run.id", ondelete="SET NULL")),

        sa.Column("status", postgresql.ENUM(name="workflow_status", create_type=False), nullable=False, server_default="queued"),

        sa.Column("started_at", sa.DateTime(timezone=True)),

        sa.Column("ended_at", sa.DateTime(timezone=True)),

        sa.Column("total_steps", sa.Integer()),

        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    op.create_table(

        "agent_run",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("workflow_run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("workflow_run.id", ondelete="CASCADE"), nullable=False),

        sa.Column("agent_name", sa.Text(), nullable=False),

        sa.Column("status", postgresql.ENUM(name="agent_status", create_type=False), nullable=False, server_default="queued"),

        sa.Column("started_at", sa.DateTime(timezone=True)),

        sa.Column("ended_at", sa.DateTime(timezone=True)),

        sa.Column("latency_ms", sa.Integer()),

        sa.Column("input_summary", postgresql.JSONB(), server_default="{}"),

        sa.Column("output_summary", postgresql.JSONB(), server_default="{}"),

        sa.Column("error", sa.Text()),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    op.create_table(

        "evaluation_run",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("workflow_run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("workflow_run.id", ondelete="SET NULL")),

        sa.Column("eval_type", sa.Text(), nullable=False),

        sa.Column("score", sa.Numeric()),

        sa.Column("details", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )



    op.create_table(

        "audit_event",

        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v4()"), primary_key=True),

        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("app_user.id", ondelete="SET NULL")),

        sa.Column("action", sa.Text(), nullable=False),

        sa.Column("resource_type", sa.Text()),

        sa.Column("resource_id", postgresql.UUID(as_uuid=True)),

        sa.Column("details", postgresql.JSONB(), nullable=False, server_default="{}"),

        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

    )





def downgrade() -> None:

    # Drop tables in reverse dependency order

    op.drop_table("audit_event")

    op.drop_table("evaluation_run")

    op.drop_table("agent_run")

    op.drop_table("workflow_run")

    op.drop_table("investment_decision")

    op.drop_table("memo_citation")

    op.drop_table("memo")

    op.drop_table("portfolio_benchmark")

    op.drop_table("portfolio_position")

    op.drop_table("portfolio")

    op.drop_table("company_kpi_observation")

    op.drop_table("kpi_definition")

    op.drop_table("evidence_item")

    op.drop_table("thesis_run")

    op.drop_table("screen_definition")

    op.drop_table("thesis_schema")

    op.drop_table("thesis")

    op.drop_table("document_chunk")

    op.drop_table("document_section")

    op.drop_table("document")

    op.drop_table("daily_price")

    op.drop_table("company")

    op.drop_table("organization_membership")

    op.drop_table("organization")

    op.drop_table("app_user")



    # Drop enums

    op.execute("DROP TYPE IF EXISTS portfolio_benchmark_type")

    op.execute("DROP TYPE IF EXISTS decision_label")

    op.execute("DROP TYPE IF EXISTS evidence_role")

    op.execute("DROP TYPE IF EXISTS agent_status")

    op.execute("DROP TYPE IF EXISTS workflow_status")

    op.execute("DROP TYPE IF EXISTS section_label")

    op.execute("DROP TYPE IF EXISTS document_type")

    op.execute("DROP TYPE IF EXISTS document_source")



    # Drop functions

    op.execute("DROP FUNCTION IF EXISTS update_chunk_tsv()")


