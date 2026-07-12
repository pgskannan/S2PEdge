import sqlalchemy as sa
from sqlalchemy import Column, String, ForeignKey, UniqueConstraint, Boolean, Integer, event
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy import DateTime

import uuid

from s2p_edge_core.base import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    supplier_code = Column(String(50), nullable=False)
    # Optional external supplier identifier used by some integrations/tests
    psid = Column(String(50), nullable=True)
    legal_name = Column(String(255), nullable=False)
    display_name = Column(String(255), nullable=False)

    default_currency = Column(String(10), nullable=False, server_default="USD")

    tax_id = Column(String(100), nullable=True)
    status = Column(String(50), nullable=False, default="ACTIVE")
    # Old lifecycle columns (kept for backward compat — will be dropped after consumer rewiring)
    lifecycle_status = Column(String(50), nullable=False, default="ACTIVE")
    is_deleted = Column(Boolean, nullable=False, default=False)
    # New schema: unified status, soft-delete, merge tracking
    supplier_status = Column(String(50), nullable=False, server_default="Active", default="Active")
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    deleted_by = Column(String(255), nullable=True)
    merged_into_supplier_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.suppliers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    merge_source = Column(String(50), nullable=True)
    merged_at = Column(DateTime(timezone=True), nullable=True)
    version = Column(Integer, nullable=False, default=1)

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

    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("tenant_id", "supplier_code", name="uq_supplier_code_per_tenant"),
        {"schema": "core"},
    )

    tenant = relationship("Tenant")
    purchase_requests = relationship(
        "PurchaseRequest",
        back_populates="supplier",
    )


@event.listens_for(Supplier, "before_insert", propagate=True)
def _set_supplier_defaults(_mapper, _connection, target: Supplier) -> None:
    """Ensure required lifecycle columns are populated for ORM inserts."""
    if not target.supplier_status:
        target.supplier_status = "Active"
    if not target.lifecycle_status:
        target.lifecycle_status = "ACTIVE"
    if not target.status:
        target.status = "ACTIVE"
    if target.version is None:
        target.version = 1
