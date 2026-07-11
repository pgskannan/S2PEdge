"""
Supplier price history for catalog items.

Tracks price, currency, and effective date range per supplier catalog item.
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy import Column, Date, DateTime, Index, Numeric, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.sql import func

from s2p_edge_core.base import Base


class SupplierPriceHistory(Base):
    __tablename__ = "supplier_price_history"

    id = Column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=sa.text("gen_random_uuid()"),
        nullable=False,
    )
    tenant_id = Column(PG_UUID(as_uuid=True), nullable=False)
    supplier_catalog_item_id = Column(PG_UUID(as_uuid=True), nullable=False)
    price = Column(Numeric(14, 4), nullable=False)
    currency = Column(String(3), nullable=False)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        Index("ix_sph_tenant", "tenant_id"),
        Index("ix_sph_catalog_item", "supplier_catalog_item_id"),
        Index("ix_sph_effective", "effective_from", "effective_to"),
        {"schema": "core"},
    )

    def __repr__(self) -> str:
        return (
            f"<SupplierPriceHistory id={self.id} item={self.supplier_catalog_item_id} "
            f"price={self.price} {self.currency}>"
        )
