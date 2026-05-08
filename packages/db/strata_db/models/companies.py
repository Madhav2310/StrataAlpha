"""Company entity and market data models."""



import uuid

from datetime import date, datetime

from decimal import Decimal



from sqlalchemy import Boolean, Date, ForeignKey, Index, Integer, Numeric, Text, BigInteger

from sqlalchemy.dialects.postgresql import JSONB, UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship



from packages.db.strata_db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin





class Company(Base, UUIDPrimaryKeyMixin, TimestampMixin):

    __tablename__ = "company"

    __table_args__ = (

        Index("idx_company_ticker", "ticker"),

        Index("idx_company_cik", "cik"),

    )



    ticker: Mapped[str | None] = mapped_column(Text)

    cik: Mapped[str | None] = mapped_column(Text)

    isin: Mapped[str | None] = mapped_column(Text)

    lei: Mapped[str | None] = mapped_column(Text)

    name: Mapped[str] = mapped_column(Text, nullable=False)

    sector: Mapped[str | None] = mapped_column(Text)

    industry: Mapped[str | None] = mapped_column(Text)

    country: Mapped[str | None] = mapped_column(Text)

    primary_exchange: Mapped[str | None] = mapped_column(Text)

    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)



    # Relationships

    documents: Mapped[list["Document"]] = relationship(back_populates="company")  # noqa: F821

    kpi_observations: Mapped[list["CompanyKpiObservation"]] = relationship(

        back_populates="company"

    )  # noqa: F821

    daily_prices: Mapped[list["DailyPrice"]] = relationship(back_populates="company")





class DailyPrice(Base):

    __tablename__ = "daily_price"

    __table_args__ = (

        Index("idx_daily_price_date", "price_date"),

    )



    company_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True),

        ForeignKey("company.id", ondelete="CASCADE"),

        primary_key=True,

    )

    price_date: Mapped[date] = mapped_column(Date, primary_key=True)

    open: Mapped[Decimal | None] = mapped_column(Numeric)

    high: Mapped[Decimal | None] = mapped_column(Numeric)

    low: Mapped[Decimal | None] = mapped_column(Numeric)

    close: Mapped[Decimal | None] = mapped_column(Numeric)

    adjusted_close: Mapped[Decimal | None] = mapped_column(Numeric)

    volume: Mapped[int | None] = mapped_column(BigInteger)

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)



    # Relationships

    company: Mapped["Company"] = relationship(back_populates="daily_prices")


