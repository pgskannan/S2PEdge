"""
Role model for tenant-scoped RBAC.
"""

from uuid import uuid4
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, ForeignKey, Index, Text, Integer, Boolean, func
from sqlalchemy.dialects.postgresql import UUID

from s2p_edge_core.base import Base


class Role(Base):
    """
    Role — named permission set within a tenant.
    Used for Role-Based Access Control (RBAC).
    """

    __tablename__ = "roles"

    __table_args__ = (
        Index("ix_roles_tenant_name", "tenant_id", "name", unique=True),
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
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)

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

    version = Column(Integer, nullable=False, default=1, server_default="1")
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<Role(id={self.id}, tenant_id={self.tenant_id}, "
            f"name={self.name!r})>"
        )
