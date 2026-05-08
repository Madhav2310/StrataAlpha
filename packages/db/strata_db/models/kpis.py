"""KPI definitions and company observations."""



import uuid

from datetime import date, datetime

from decimal import Decimal



from sqlalchemy import Date, ForeignKey, Index, Integer, Numeric, Text, UniqueConstraint

from sqlalchemy.dialects.postgresql import JSONB, UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship



from packages.db.strata_db.base import Base, UUIDPrimaryKeyMixin





class KpiDefinition(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "kpi_definition"



    name: Mapped[str] = mapped_column(Text, unique=True, nullable=False)

    display_name: Mapped[str] = mapped_column(Text, nullable=False)

    category: Mapped[str] = mapped_column(Text, nullable=False)

    unit: Mapped[str | None] = mapped_column(Text)

    description: Mapped[str | None] = mapped_column(Text)

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)



    # Relationships

    observations: Mapped[list["CompanyKpiObservation"]] = relationship(

        back_populates="kpi_definition"

    )





class CompanyKpiObservation(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "company_kpi_observation"

    __table_args__ = (

        UniqueConstraint(

            "company_id", "kpi_definition_id", "period_type",

            "fiscal_year", "fiscal_quarter", "period_end",

            name="uq_company_kpi_period",

        ),

        Index("idx_company_kpi_company_period", "company_id", "period_end"),

    )



    company_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("company.id", ondelete="CASCADE"), nullable=False

    )

    kpi_definition_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("kpi_definition.id", ondelete="CASCADE"), nullable=False

    )

    period_type: Mapped[str] = mapped_column(Text, nullable=False)  # quarterly, annual, ttm

    fiscal_year: Mapped[int | None] = mapped_column(Integer)

    fiscal_quarter: Mapped[int | None] = mapped_column(Integer)

    period_end: Mapped[date | None] = mapped_column(Date)

    value: Mapped[Decimal | None] = mapped_column(Numeric)

    currency: Mapped[str | None] = mapped_column(Text)

    source_document_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("document.id", ondelete="SET NULL")

    )

    source_section_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("document_section.id", ondelete="SET NULL")

    )

    source_chunk_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("document_chunk.id", ondelete="SET NULL")

    )

    confidence: Mapped[Decimal | None] = mapped_column(Numeric)

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    company: Mapped["Company"] = relationship(back_populates="kpi_observations")  # noqa: F821

    kpi_definition: Mapped["KpiDefinition"] = relationship(back_populates="observations")


