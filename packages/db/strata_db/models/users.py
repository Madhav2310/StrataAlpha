"""User and organization models."""



import uuid

from datetime import datetime



from sqlalchemy import ForeignKey, String, Text, UniqueConstraint

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship



from packages.db.strata_db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin





class AppUser(Base, UUIDPrimaryKeyMixin, TimestampMixin):

    __tablename__ = "app_user"



    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)

    full_name: Mapped[str | None] = mapped_column(Text)

    role: Mapped[str] = mapped_column(String(50), nullable=False, default="analyst")



    # Relationships

    memberships: Mapped[list["OrganizationMembership"]] = relationship(back_populates="user")

    theses: Mapped[list["Thesis"]] = relationship(back_populates="owner")  # noqa: F821

    portfolios: Mapped[list["Portfolio"]] = relationship(back_populates="owner")  # noqa: F821





class Organization(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "organization"



    name: Mapped[str] = mapped_column(Text, nullable=False)

    slug: Mapped[str] = mapped_column(Text, unique=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(

        nullable=False, server_default="now()"

    )



    # Relationships

    memberships: Mapped[list["OrganizationMembership"]] = relationship(

        back_populates="organization"

    )





class OrganizationMembership(Base):

    __tablename__ = "organization_membership"

    __table_args__ = (

        UniqueConstraint("organization_id", "user_id"),

    )



    organization_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("organization.id", ondelete="CASCADE"), primary_key=True

    )

    user_id: Mapped[uuid.UUID] = mapped_column(

        UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE"), primary_key=True

    )

    role: Mapped[str] = mapped_column(String(50), nullable=False, default="member")

    created_at: Mapped[datetime] = mapped_column(

        nullable=False, server_default="now()"

    )



    # Relationships

    organization: Mapped["Organization"] = relationship(back_populates="memberships")

    user: Mapped["AppUser"] = relationship(back_populates="memberships")


