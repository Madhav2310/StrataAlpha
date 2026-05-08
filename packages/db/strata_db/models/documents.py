"""Document, section, and chunk models — the core content layer."""



import uuid

from datetime import date, datetime



from sqlalchemy import (

    Date,

    Enum,

    ForeignKey,

    Index,

    Integer,

    Text,

)

from sqlalchemy.dialects.postgresql import JSONB, UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship



from packages.db.strata_db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

from packages.db.strata_db.models.enums import DocumentSource, DocumentType, SectionLabel



# pgvector column type — imported at runtime when pgvector is installed

try:

    from pgvector.sqlalchemy import Vector

except ImportError:

    Vector = None  # type: ignore





class Document(Base, UUIDPrimaryKeyMixin, TimestampMixin):

    __tablename__ = "document"

    __table_args__ = (

        Index("idx_document_company_type_date", "company_id", "doc_type", "published_at"),

        Index("idx_document_metadata_gin", "metadata", postgresql_using="gin"),

    )



    company_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("company.id", ondelete="SET NULL")

    )

    source: Mapped[DocumentSource] = mapped_column(

        Enum(DocumentSource, name="document_source", create_constraint=True), nullable=False

    )

    doc_type: Mapped[DocumentType] = mapped_column(

        Enum(DocumentType, name="document_type", create_constraint=True), nullable=False

    )

    title: Mapped[str | None] = mapped_column(Text)

    external_id: Mapped[str | None] = mapped_column(Text)

    url: Mapped[str | None] = mapped_column(Text)

    published_at: Mapped[datetime | None] = mapped_column()

    fiscal_year: Mapped[int | None] = mapped_column(Integer)

    fiscal_quarter: Mapped[int | None] = mapped_column(Integer)

    filing_date: Mapped[date | None] = mapped_column(Date)

    event_date: Mapped[date | None] = mapped_column(Date)

    language: Mapped[str] = mapped_column(Text, nullable=False, default="en")

    raw_blob_path: Mapped[str | None] = mapped_column(Text)

    parsed_blob_path: Mapped[str | None] = mapped_column(Text)

    checksum: Mapped[str | None] = mapped_column(Text)

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)



    # Relationships

    company: Mapped["Company"] = relationship(back_populates="documents")  # noqa: F821

    sections: Mapped[list["DocumentSection"]] = relationship(

        back_populates="document", cascade="all, delete-orphan"

    )

    chunks: Mapped[list["DocumentChunk"]] = relationship(

        back_populates="document", cascade="all, delete-orphan"

    )





class DocumentSection(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "document_section"

    __table_args__ = (

        Index("idx_document_section_doc_order", "document_id", "section_order"),

        Index("idx_document_section_label", "label"),

    )



    document_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("document.id", ondelete="CASCADE"), nullable=False

    )

    parent_section_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("document_section.id", ondelete="SET NULL")

    )

    label: Mapped[SectionLabel] = mapped_column(

        Enum(SectionLabel, name="section_label", create_constraint=True),

        nullable=False,

        default=SectionLabel.other,

    )

    title: Mapped[str | None] = mapped_column(Text)

    section_order: Mapped[int] = mapped_column(Integer, nullable=False)

    page_start: Mapped[int | None] = mapped_column(Integer)

    page_end: Mapped[int | None] = mapped_column(Integer)

    char_start: Mapped[int | None] = mapped_column(Integer)

    char_end: Mapped[int | None] = mapped_column(Integer)

    text: Mapped[str] = mapped_column(Text, nullable=False)

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    document: Mapped["Document"] = relationship(back_populates="sections")

    chunks: Mapped[list["DocumentChunk"]] = relationship(back_populates="section")

    parent: Mapped["DocumentSection | None"] = relationship(remote_side="DocumentSection.id")





class DocumentChunk(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "document_chunk"

    __table_args__ = (

        Index("idx_document_chunk_doc_order", "document_id", "chunk_order"),

        Index("idx_document_chunk_metadata_gin", "metadata", postgresql_using="gin"),

    )



    document_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("document.id", ondelete="CASCADE"), nullable=False

    )

    section_id: Mapped[uuid.UUID | None] = mapped_column(

        UUID(as_uuid=True), ForeignKey("document_section.id", ondelete="SET NULL")

    )

    chunk_order: Mapped[int] = mapped_column(Integer, nullable=False)

    text: Mapped[str] = mapped_column(Text, nullable=False)

    token_count: Mapped[int | None] = mapped_column(Integer)

    # embedding column: VECTOR(1536) — added via migration with pgvector

    # We define it conditionally so the model works even without pgvector installed

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default="now()")



    # Relationships

    document: Mapped["Document"] = relationship(back_populates="chunks")

    section: Mapped["DocumentSection | None"] = relationship(back_populates="chunks")





# Add the vector column if pgvector is available

if Vector is not None:

    DocumentChunk.embedding = mapped_column(Vector(1536), nullable=True)


