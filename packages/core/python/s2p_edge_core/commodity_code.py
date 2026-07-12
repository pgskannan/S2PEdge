"""
Commodity Code model — hierarchical procurement classification.
Mirrors the existing commodity_codes table for FK compatibility with
GL mappings and supplier master data.

!!! WARNING — DUPLICATES ProcuraAI/backend/app/db/models/commodity_code.py !!!
The ProcuraAI original also has CommodityCodeVersion and CommodityAuditLog
companion tables (for change tracking) which this copy lacks. This model is a
load-bearing FK target for commodity_gl_mapping.py, gl_mapping.py, item.py, and
supplier_master_data.py and cannot be removed until ProcuraAI repoints to import
from s2p_edge_core. Until then, the public.commodity_codes table in ProcuraAI is
the source of truth.
"""

from uuid import uuid4
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from s2p_edge_core.base import Base


class CommodityCode(Base):
    """
    Hierarchical commodity code taxonomy (max depth 6).
    Follows UNSPSC or custom classification schemes.
    """

    __tablename__ = "commodity_codes"

    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="ux_commodity_code_per_tenant"),
        Index("ix_commodity_code_parent_level", "parent_id", "level"),
        Index("ix_commodity_code_tenant_active", "tenant_id", "is_active"),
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
    code = Column(String(50), nullable=False, index=True)
    description = Column(String(500), nullable=False)
    parent_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.commodity_codes.id", ondelete="SET NULL"),
        nullable=True,
    )
    level = Column(Integer, nullable=False)  # 0-6 (0=root, 6=leaf max)
    source_type = Column(
        String(20), nullable=False, server_default="CUSTOM"
    )  # UNSPSC | CUSTOM
    is_active = Column(Boolean, default=True, nullable=False)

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
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("core.users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    parent = relationship(
        "CommodityCode",
        remote_side=[id],
        backref="children",
        foreign_keys=[parent_id],
    )

    def __repr__(self) -> str:
        return (
            f"<CommodityCode(id={self.id}, code={self.code!r}, "
            f"level={self.level}, is_active={self.is_active})>"
        )
