"""Thesis, thesis runs, screens, and evidence models."""



import uuid

from datetime import datetime

from decimal import Decimal



from sqlalchemy import Enum, ForeignKey, Index, Integer, Numeric, Text

from sqlalchemy.dialects.postgresql import JSONB, UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship



from packages.db.strata_db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

from packages.db.strata_db.models.enums import EvidenceRole, WorkflowStatus





class Thesis(Base, UUIDPrimaryKeyMixin, TimestampMixin):

    __tablename__ = "thesis"



    organization_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("organization.id", ondelete="CASCADE")

    )

    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="SET NULL")

    )

    title: Mapped[str] = mapped_column(Text, nullable=False)

    raw_text: Mapped[str] = mapped_column(Text, nullable=False)

    horizon: Mapped[str | None] = mapped_column(Text)

    universe_filter: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    status: Mapped[str] = mapped_column(Text, nullable=False, default="draft")



    # Relationships

    owner: Mapped["AppUser"] = relationship(back_populates="theses")  # noqa: F821

    schema_: Mapped["ThesisSchema | None"] = relationship(

        back_populates="thesis", uselist=False, cascade="all, delete-orphan"

    )

    runs: Mapped[list["ThesisRun"]] = relationship(

        back_populates="thesis", cascade="all, delete-orphan"

    )





class ThesisSchema(Base):

    __tablename__ = "thesis_schema"

    __table_args__ = (

        Index("idx_thesis_schema_gin", "parsed_json", postgresql_using="gin"),

    )



    thesis_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("thesis.id", ondelete="CASCADE"), primary_key=True

    )

    schema_version: Mapped[str] = mapped_column(Text, nullable=False)

    parsed_json: Mapped[dict] = mapped_column(JSONB, nullable=False)

    model_name: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    thesis: Mapped["Thesis"] = relationship(back_populates="schema_")





class ScreenDefinition(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "screen_definition"



    organization_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("organization.id", ondelete="CASCADE")

    )

    name: Mapped[str] = mapped_column(Text, nullable=False)

    description: Mapped[str | None] = mapped_column(Text)

    screen_type: Mapped[str] = mapped_column(Text, nullable=False)  # kpi, valuation, theme, portfolio

    definition_json: Mapped[dict] = mapped_column(JSONB, nullable=False)

    created_by: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="SET NULL")

    )

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")





class ThesisRun(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "thesis_run"



    thesis_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("thesis.id", ondelete="CASCADE"), nullable=False

    )

    portfolio_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("portfolio.id", ondelete="SET NULL")

    )

    run_reason: Mapped[str | None] = mapped_column(Text)

    status: Mapped[WorkflowStatus] = mapped_column(

        Enum(WorkflowStatus, name="workflow_status", create_constraint=True),

        nullable=False,

        default=WorkflowStatus.queued,

    )

    started_at: Mapped[datetime | None] = mapped_column()

    ended_at: Mapped[datetime | None] = mapped_column()

    trigger_user_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="SET NULL")

    )

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    thesis: Mapped["Thesis"] = relationship(back_populates="runs")

    evidence_items: Mapped[list["EvidenceItem"]] = relationship(

        back_populates="thesis_run", cascade="all, delete-orphan"

    )

    memos: Mapped[list["Memo"]] = relationship(back_populates="thesis_run")  # noqa: F821

    workflow_runs: Mapped[list["WorkflowRun"]] = relationship(  # noqa: F821

        back_populates="thesis_run"

    )





class EvidenceItem(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "evidence_item"

    __table_args__ = (

        Index("idx_evidence_item_run_company", "thesis_run_id", "company_id"),

        Index("idx_evidence_item_theme", "theme"),

    )



    thesis_run_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("thesis_run.id", ondelete="CASCADE"), nullable=False

    )

    company_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("company.id", ondelete="SET NULL")

    )

    document_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("document.id", ondelete="SET NULL")

    )

    section_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("document_section.id", ondelete="SET NULL")

    )

    chunk_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("document_chunk.id", ondelete="SET NULL")

    )

    role: Mapped[EvidenceRole] = mapped_column(

        Enum(EvidenceRole, name="evidence_role", create_constraint=True), nullable=False

    )

    theme: Mapped[str | None] = mapped_column(Text)

    claim: Mapped[str | None] = mapped_column(Text)

    score: Mapped[Decimal | None] = mapped_column(Numeric)

    rank_within_company: Mapped[int | None] = mapped_column(Integer)

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    thesis_run: Mapped["ThesisRun"] = relationship(back_populates="evidence_items")


