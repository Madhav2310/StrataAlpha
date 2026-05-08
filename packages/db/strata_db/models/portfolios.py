"""Portfolio, positions, and benchmark models."""



import uuid

from datetime import date, datetime

from decimal import Decimal



from sqlalchemy import Date, Enum, ForeignKey, Index, Numeric, Text

from sqlalchemy.dialects.postgresql import JSONB, UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship



from packages.db.strata_db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

from packages.db.strata_db.models.enums import PortfolioBenchmarkType





class Portfolio(Base, UUIDPrimaryKeyMixin, TimestampMixin):

    __tablename__ = "portfolio"



    organization_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("organization.id", ondelete="CASCADE")

    )

    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="SET NULL")

    )

    name: Mapped[str] = mapped_column(Text, nullable=False)

    description: Mapped[str | None] = mapped_column(Text)

    as_of_date: Mapped[date | None] = mapped_column(Date)

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)



    # Relationships

    owner: Mapped["AppUser"] = relationship(back_populates="portfolios")  # noqa: F821

    positions: Mapped[list["PortfolioPosition"]] = relationship(

        back_populates="portfolio", cascade="all, delete-orphan"

    )

    benchmarks: Mapped[list["PortfolioBenchmark"]] = relationship(

        back_populates="portfolio", cascade="all, delete-orphan"

    )





class PortfolioPosition(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "portfolio_position"

    __table_args__ = (

        Index("idx_portfolio_position_portfolio", "portfolio_id"),

    )



    portfolio_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("portfolio.id", ondelete="CASCADE"), nullable=False

    )

    company_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("company.id", ondelete="SET NULL")

    )

    raw_ticker: Mapped[str | None] = mapped_column(Text)

    weight: Mapped[Decimal | None] = mapped_column(Numeric)

    shares: Mapped[Decimal | None] = mapped_column(Numeric)

    market_value: Mapped[Decimal | None] = mapped_column(Numeric)

    cost_basis: Mapped[Decimal | None] = mapped_column(Numeric)

    currency: Mapped[str | None] = mapped_column(Text)

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    portfolio: Mapped["Portfolio"] = relationship(back_populates="positions")





class PortfolioBenchmark(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "portfolio_benchmark"



    portfolio_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("portfolio.id", ondelete="CASCADE"), nullable=False

    )

    benchmark_type: Mapped[PortfolioBenchmarkType] = mapped_column(

        Enum(PortfolioBenchmarkType, name="portfolio_benchmark_type", create_constraint=True),

        nullable=False,

    )

    benchmark_name: Mapped[str] = mapped_column(Text, nullable=False)

    benchmark_ref: Mapped[str | None] = mapped_column(Text)

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    portfolio: Mapped["Portfolio"] = relationship(back_populates="benchmarks")


