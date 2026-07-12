"""
Address model — polymorphic address for Suppliers, Users, and Tenants.

NOTE: This is an intentional, disclosed extraction from
ProcuraAI/backend/app/db/models/address.py (public.addresses), not a discovered
duplicate. The ProcuraAI original remains the source of truth for live data
until the physical public.* -> core.* migration is completed and ProcuraAI
repoints to import from s2p_edge_core. That migration must also rename the
live table's valid_from/valid_to columns to effective_from/effective_to (see
Data Mapping tab, row 15) — the ORM rename here does not touch the live schema.
"""

from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID

from s2p_edge_core.base import Base


class Address(Base):
    """Polymorphic address entity (SUPPLIER / USER / TENANT)."""

    __tablename__ = "addresses"

    __table_args__ = (
        CheckConstraint(
            "entity_type IN ('SUPPLIER', 'USER', 'TENANT')",
            name="chk_address_entity_type",
        ),
        CheckConstraint(
            "usage_type IN ('SHIP_TO', 'BILL_TO', 'REMIT_TO', 'HEAD_OFFICE')",
            name="chk_address_usage_type",
        ),
        UniqueConstraint(
            "entity_type",
            "entity_id",
            "usage_type",
            "active",
            name="uq_active_address_per_usage",
        ),
        {"schema": "core"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.tenants.id", ondelete="CASCADE"),
        nullable=False,
    )

    entity_type = Column(String(50), nullable=False)   # SUPPLIER, USER, TENANT
    entity_id = Column(UUID(as_uuid=True), nullable=False)

    usage_type = Column(String(50), nullable=False)    # SHIP_TO, BILL_TO, REMIT_TO, HEAD_OFFICE

    line1 = Column(String(255), nullable=False)
    line2 = Column(String(255), nullable=True)
    city = Column(String(100), nullable=False)
    state = Column(String(100), nullable=True)
    postal_code = Column(String(20), nullable=False)
    country = Column(String(100), nullable=False)

    active = Column(Boolean, nullable=False, default=True)

    # SCD2 / audit columns
    effective_from = Column(DateTime(timezone=True), nullable=True)
    effective_to = Column(DateTime(timezone=True), nullable=True)
    is_current = Column(
        Boolean,
        nullable=False,
        server_default="true",
    )

    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    def __repr__(self) -> str:
        return (
            f"<Address(id={self.id}, entity_type={self.entity_type!r}, "
            f"usage_type={self.usage_type!r})>"
        )
