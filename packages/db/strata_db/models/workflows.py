"""Workflow runs, agent runs, evaluation, and audit models."""



import uuid

from datetime import datetime

from decimal import Decimal



from sqlalchemy import Enum, ForeignKey, Index, Integer, Numeric, Text

from sqlalchemy.dialects.postgresql import JSONB, UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship



from packages.db.strata_db.base import Base, UUIDPrimaryKeyMixin

from packages.db.strata_db.models.enums import AgentStatus, WorkflowStatus





class WorkflowRun(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "workflow_run"



    thesis_run_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("thesis_run.id", ondelete="CASCADE")

    )

    workflow_name: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[WorkflowStatus] = mapped_column(

        Enum(WorkflowStatus, name="workflow_status", create_constraint=True),

        nullable=False,

        default=WorkflowStatus.queued,

    )

    started_at: Mapped[datetime | None] = mapped_column()

    ended_at: Mapped[datetime | None] = mapped_column()

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    thesis_run: Mapped["ThesisRun | None"] = relationship(  # noqa: F821

        back_populates="workflow_runs"

    )

    agent_runs: Mapped[list["AgentRun"]] = relationship(

        back_populates="workflow_run", cascade="all, delete-orphan"

    )

    evaluations: Mapped[list["EvaluationRun"]] = relationship(back_populates="workflow_run")





class AgentRun(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "agent_run"

    __table_args__ = (

        Index("idx_agent_run_workflow", "workflow_run_id", "step_order"),

    )



    workflow_run_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("workflow_run.id", ondelete="CASCADE"), nullable=False

    )

    agent_name: Mapped[str] = mapped_column(Text, nullable=False)

    step_order: Mapped[int] = mapped_column(Integer, nullable=False)

    status: Mapped[AgentStatus] = mapped_column(

        Enum(AgentStatus, name="agent_status", create_constraint=True),

        nullable=False,

        default=AgentStatus.queued,

    )

    input_json: Mapped[dict] = mapped_column(JSONB, nullable=False)

    output_json: Mapped[dict | None] = mapped_column(JSONB)

    model_name: Mapped[str | None] = mapped_column(Text)

    prompt_template: Mapped[str | None] = mapped_column(Text)

    prompt_tokens: Mapped[int | None] = mapped_column(Integer)

    completion_tokens: Mapped[int | None] = mapped_column(Integer)

    latency_ms: Mapped[int | None] = mapped_column(Integer)

    error_text: Mapped[str | None] = mapped_column(Text)

    started_at: Mapped[datetime | None] = mapped_column()

    ended_at: Mapped[datetime | None] = mapped_column()

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    workflow_run: Mapped["WorkflowRun"] = relationship(back_populates="agent_runs")





class EvaluationRun(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "evaluation_run"



    workflow_run_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("workflow_run.id", ondelete="CASCADE")

    )

    evaluation_type: Mapped[str] = mapped_column(Text, nullable=False)

    metric_name: Mapped[str] = mapped_column(Text, nullable=False)

    metric_value: Mapped[Decimal | None] = mapped_column(Numeric)

    metric_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    workflow_run: Mapped["WorkflowRun | None"] = relationship(back_populates="evaluations")





class AuditEvent(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "audit_event"

    __table_args__ = (

        Index("idx_audit_event_org_time", "organization_id", "created_at"),

    )



    organization_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("organization.id", ondelete="CASCADE")

    )

    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="SET NULL")

    )

    event_type: Mapped[str] = mapped_column(Text, nullable=False)

    object_type: Mapped[str] = mapped_column(Text, nullable=False)

    object_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))

    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")


