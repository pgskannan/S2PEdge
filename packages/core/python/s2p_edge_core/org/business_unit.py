"""
Business Unit Dimension Model

Dimension table for business units in budget allocations.
"""

from uuid import UUID
from datetime import datetime
from typing import Optional

import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from s2p_edge_core.base import Base


class BusinessUnit(Base):
    """
    Business Unit dimension for budget allocations.
    """
    __tablename__ = "business_units"

    __table_args__ = (
        Index("ix_business_units_tenant_code", "tenant_id", "business_unit_code", unique=True),
        Index("ix_business_units_tenant_active", "tenant_id", "is_active"),
        Index("ix_business_units_code", "business_unit_code"),
        Index("ix_business_units_parent", "parent_business_unit_code"),
        {"schema": "core"},
    )

    id = Column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
        nullable=False,
    )
    tenant_id = Column(
        PG_UUID(as_uuid=True),
        sa.ForeignKey("core.tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    business_unit_code = Column(String(20), nullable=False)
    business_unit_name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    parent_business_unit_code = Column(String(20), nullable=True)
    is_active = Column(Boolean, nullable=False, server_default="true")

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
        server_default=sa.text("true"),
    )

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return (
            f"<BusinessUnit(id={self.id}, code={self.business_unit_code}, "
            f"name={self.business_unit_name}, active={self.is_active})>"
        )
