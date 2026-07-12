"""
WBS Element Dimension Model

Dimension table for WBS (Work Breakdown Structure) elements in budget allocations.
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


class WBSElement(Base):
    """
    WBS Element dimension for budget allocations.
    """
    __tablename__ = "wbs_elements"

    __table_args__ = (
        Index("ix_wbs_elements_tenant_code", "tenant_id", "wbs_element_code", unique=True),
        Index("ix_wbs_elements_tenant_active", "tenant_id", "is_active"),
        Index("ix_wbs_elements_code", "wbs_element_code"),
        Index("ix_wbs_elements_parent", "parent_wbs_code"),
        Index("ix_wbs_elements_level", "level"),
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
    wbs_element_code = Column(String(24), nullable=False)
    wbs_element_name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    parent_wbs_code = Column(String(24), nullable=True)
    level = Column(String(10), nullable=True)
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
            f"<WBSElement(id={self.id}, code={self.wbs_element_code}, "
            f"name={self.wbs_element_name}, active={self.is_active})>"
        )
