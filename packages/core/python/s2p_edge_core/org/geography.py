"""
Geography Dimension Model

Dimension table for geographies in budget allocations.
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


class Geography(Base):
    """
    Geography dimension for budget allocations.
    """
    __tablename__ = "geographies"

    __table_args__ = (
        Index("ix_geographies_tenant_code", "tenant_id", "geography_code", unique=True),
        Index("ix_geographies_tenant_active", "tenant_id", "is_active"),
        Index("ix_geographies_code", "geography_code"),
        Index("ix_geographies_parent", "parent_geography_code"),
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
    geography_code = Column(String(20), nullable=False)
    geography_name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    geography_type = Column(String(50), nullable=True)
    parent_geography_code = Column(String(20), nullable=True)
    country_code = Column(String(3), nullable=True)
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
            f"<Geography(id={self.id}, code={self.geography_code}, "
            f"name={self.geography_name}, active={self.is_active})>"
        )
