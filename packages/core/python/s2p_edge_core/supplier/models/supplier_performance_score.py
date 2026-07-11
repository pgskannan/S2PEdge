"""
Supplier performance scoring for enterprise procurement.

Stores periodic scores: on-time delivery, quality, price variance, overall.
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy import Column, Date, DateTime, ForeignKeyConstraint, Index, Numeric
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.sql import func

from s2p_edge_core.base import Base


class SupplierPerformanceScore(Base):
    __tablename__ = "supplier_performance_scores"

    id = Column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=sa.text("gen_random_uuid()"),
        nullable=False,
    )
    tenant_id = Column(PG_UUID(as_uuid=True), nullable=False)
    supplier_id = Column(PG_UUID(as_uuid=True), nullable=False)
    score_period_start = Column(Date, nullable=False)
    score_period_end = Column(Date, nullable=False)
    on_time_delivery_score = Column(Numeric(5, 2), nullable=True)
    quality_score = Column(Numeric(5, 2), nullable=True)
    price_variance_score = Column(Numeric(5, 2), nullable=True)
    overall_score = Column(Numeric(5, 2), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        ForeignKeyConstraint(["supplier_id"], ["core.suppliers.id"], ondelete="CASCADE"),
        Index("ix_sps_tenant", "tenant_id"),
        Index("ix_sps_supplier", "supplier_id"),
        Index("ix_sps_period", "score_period_start", "score_period_end"),
        {"schema": "core"},
    )

    def __repr__(self) -> str:
        return (
            f"<SupplierPerformanceScore id={self.id} supplier_id={self.supplier_id} "
            f"period={self.score_period_start}/{self.score_period_end}>"
        )
