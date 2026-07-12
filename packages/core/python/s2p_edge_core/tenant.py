"""
Tenant model for multi-tenant isolation.
Each tenant represents an organization using the platform.

!!! WARNING — DUPLICATES ProcuraAI/backend/app/db/models/tenant.py (public.tenants) !!!
This model is a load-bearing FK target for 23+ other core models (every org table,
Supplier, GLAccount, Currency, PaymentTerms, Address, Item, Category, CommodityCode,
Role, User) and cannot be removed until the physical migration of public.* data into
core.* is completed and ProcuraAI repoints to import from s2p_edge_core. Until then,
the public.tenants table in ProcuraAI is the source of truth; this copy exists solely
as an FK anchor for the core schema.
"""

from uuid import uuid4
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import JSON, Column, String, Boolean, DateTime, Index, event, func
from sqlalchemy.dialects.postgresql import UUID, JSONB

from s2p_edge_core.base import Base


class Tenant(Base):
    """
    Tenant — top-level organizational entity.
    All domain data is scoped to a single tenant.
    """

    __tablename__ = "tenants"

    __table_args__ = (
        Index("ix_tenants_code", "code", unique=True),
        {"schema": "core"},
    )

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        nullable=False,
    )
    name = Column(String(255), unique=True, nullable=False, index=True)
    code = Column(String(50), unique=True, nullable=True, index=True)
    display_name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Subscription tier for billing/plan model
    # NOTE: "free" is a placeholder default. No tier enum or billing model
    # exists in this codebase yet — when one is defined, convert this to an
    # Enum column referencing that type.
    subscription_tier = Column(
        String(50),
        nullable=False,
        server_default=sa.text("'free'"),
        default="free",
    )

    # Tenant-level feature toggles (JSONB on PostgreSQL, JSON elsewhere)
    config_flags = Column(
        JSON()
        .with_variant(JSONB, "postgresql"),
        nullable=True,
        default=dict,
        server_default=sa.text("'{}'::jsonb"),
    )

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

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<Tenant(id={self.id}, name={self.name!r}, "
            f"code={self.code!r}, is_active={self.is_active})>"
        )


@event.listens_for(Tenant, "before_insert")
def _tenant_before_insert(mapper, connection, target):
    """Ensure display_name defaults to name when not explicitly provided."""
    if not getattr(target, "display_name", None):
        target.display_name = target.name
