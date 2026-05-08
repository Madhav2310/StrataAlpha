"""SQLAlchemy declarative base and shared mixins."""



import uuid

from datetime import datetime, timezone



from sqlalchemy import DateTime, func

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column





class Base(DeclarativeBase):

    """Base class for all StrataAlpha ORM models."""



    pass





class UUIDPrimaryKeyMixin:

    """Mixin that adds a UUID primary key."""



    id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True),

        primary_key=True,

        default=uuid.uuid4,

        server_default=func.uuid_generate_v4(),

    )





class TimestampMixin:

    """Mixin that adds created_at and updated_at timestamps."""



    created_at: Mapped[datetime] = mapped_column(

        DateTime(timezone=True),

        default=lambda: datetime.now(timezone.utc),

        server_default=func.now(),

        nullable=False,

    )

    updated_at: Mapped[datetime] = mapped_column(

        DateTime(timezone=True),

        default=lambda: datetime.now(timezone.utc),

        server_default=func.now(),

        onupdate=lambda: datetime.now(timezone.utc),

        nullable=False,

    )


