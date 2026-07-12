"""
Internal Order Dimension Model

Dimension table for internal orders in budget allocations.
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


class InternalOrder(Base):
    """
    Internal Order dimension for budget allocations.
    """
    __tablename__ = "internal_orders"

    __table_args__ = (
        Index("ix_internal_orders_tenant_code", "tenant_id", "internal_order_code", unique=True),
        Index("ix_internal_orders_tenant_active", "tenant_id", "is_active"),
        Index("ix_internal_orders_code", "internal_order_code"),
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
    internal_order_code = Column(String(20), nullable=False)
    internal_order_name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    order_type = Column(String(50), nullable=True)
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
            f"<InternalOrder(id={self.id}, code={self.internal_order_code}, "
            f"name={self.internal_order_name}, active={self.is_active})>"
        )
