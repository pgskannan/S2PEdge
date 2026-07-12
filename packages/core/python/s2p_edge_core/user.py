"""
User model for tenant-scoped user accounts.

!!! WARNING — DUPLICATES ProcuraAI/backend/app/db/models/user.py (public.users) !!!
This model is a load-bearing FK target for audit.py, commodity_code.py,
commodity_gl_mapping.py, and gl_mapping.py (via created_by/updated_by). It cannot
be removed until the physical migration of public.* data into core.* is completed
and ProcuraAI repoints to import from s2p_edge_core. Until then, the public.users
table in ProcuraAI is the source of truth (and is RLS-protected); this copy exists
solely as an FK anchor for the core schema.

Note: core.users omits user_code, token_version, pr_defaults_json, and
last_notification_digest_at which the live public.users table has.
"""

from uuid import uuid4
from datetime import datetime, timezone

from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Index, Integer, func
from sqlalchemy.dialects.postgresql import UUID

from s2p_edge_core.base import Base


class User(Base):
    """
    User — tenant-scoped user account with role assignment.
    Email is unique within a tenant.
    """

    __tablename__ = "users"

    __table_args__ = (
        Index("ix_users_tenant_email", "tenant_id", "email", unique=True),
        {"schema": "core"},
    )

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        nullable=False,
    )
    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    department = Column(String(255), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    role_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.roles.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_active = Column(Boolean, nullable=False, default=True)

    # SCD2 / audit columns
    effective_from = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    effective_to = Column(
        DateTime(timezone=True),
        nullable=True,
    )
    is_current = Column(
        Boolean,
        nullable=False,
        server_default="true",
    )

    version = Column(Integer, nullable=False, default=1)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<User(id={self.id}, tenant_id={self.tenant_id}, "
            f"email={self.email!r}, full_name={self.full_name!r})>"
        )
