"""Memo, citation, and investment decision models."""



import uuid

from datetime import datetime

from decimal import Decimal



from sqlalchemy import Enum, ForeignKey, Integer, Numeric, Text

from sqlalchemy.dialects.postgresql import JSONB, UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship



from packages.db.strata_db.base import Base, UUIDPrimaryKeyMixin

from packages.db.strata_db.models.enums import DecisionLabel





class Memo(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "memo"



    thesis_run_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("thesis_run.id", ondelete="CASCADE"), nullable=False

    )

    portfolio_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("portfolio.id", ondelete="SET NULL")

    )

    company_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("company.id", ondelete="SET NULL")

    )

    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    title: Mapped[str] = mapped_column(Text, nullable=False)

    summary: Mapped[str | None] = mapped_column(Text)

    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)

    content_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    model_name: Mapped[str | None] = mapped_column(Text)

    created_by: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="SET NULL")

    )

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    thesis_run: Mapped["ThesisRun"] = relationship(back_populates="memos")  # noqa: F821

    citations: Mapped[list["MemoCitation"]] = relationship(

        back_populates="memo", cascade="all, delete-orphan"

    )

    decisions: Mapped[list["InvestmentDecision"]] = relationship(back_populates="memo")





class MemoCitation(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "memo_citation"



    memo_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("memo.id", ondelete="CASCADE"), nullable=False

    )

    evidence_item_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("evidence_item.id", ondelete="CASCADE"), nullable=False

    )

    citation_order: Mapped[int] = mapped_column(Integer, nullable=False)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    memo: Mapped["Memo"] = relationship(back_populates="citations")





class InvestmentDecision(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "investment_decision"



    thesis_run_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("thesis_run.id", ondelete="CASCADE"), nullable=False

    )

    memo_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("memo.id", ondelete="SET NULL")

    )

    company_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("company.id", ondelete="SET NULL")

    )

    decision: Mapped[DecisionLabel] = mapped_column(

        Enum(DecisionLabel, name="decision_label", create_constraint=True), nullable=False

    )

    confidence: Mapped[Decimal | None] = mapped_column(Numeric)

    rationale: Mapped[str | None] = mapped_column(Text)

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    memo: Mapped["Memo | None"] = relationship(back_populates="decisions")


