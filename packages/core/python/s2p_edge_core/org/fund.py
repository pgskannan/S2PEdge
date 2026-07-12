"""
Fund Dimension Model

Dimension table for funds in budget allocations.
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


class Fund(Base):
    """
    Fund dimension for budget allocations.
    """
    __tablename__ = "funds"

    __table_args__ = (
        Index("ix_funds_tenant_code", "tenant_id", "fund_code", unique=True),
        Index("ix_funds_tenant_active", "tenant_id", "is_active"),
        Index("ix_funds_code", "fund_code"),
        Index("ix_funds_type", "fund_type"),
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
    fund_code = Column(String(20), nullable=False)
    fund_name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    fund_type = Column(String(50), nullable=True)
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
            f"<Fund(id={self.id}, code={self.fund_code}, "
            f"name={self.fund_name}, active={self.is_active})>"
        )
