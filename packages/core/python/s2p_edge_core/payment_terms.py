"""
Payment Terms model — supplier payment term configuration.

NOTE: This is an intentional, disclosed extraction from
ProcuraAI/backend/app/db/models/payment_terms.py (public.payment_terms), not a
discovered duplicate. The ProcuraAI original remains the source of truth for
live data until the physical public.* -> core.* migration is completed and
ProcuraAI repoints to import from s2p_edge_core.
"""

from uuid import uuid4

from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from s2p_edge_core.base import Base


class PaymentTerms(Base):
    """Payment term definition (e.g. Net 30, 2% 10 Net 30)."""

    __tablename__ = "payment_terms"

    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_payment_terms_per_tenant"),
        {"schema": "core"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    code = Column(String(50), nullable=False)
    description = Column(String(255), nullable=True)

    net_days = Column(Integer, nullable=False)
    discount_percentage = Column(Integer, nullable=True)
    discount_days = Column(Integer, nullable=True)

    active = Column(Boolean, nullable=False, default=True)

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

    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    tenant = relationship("Tenant")

    def __repr__(self) -> str:
        return (
            f"<PaymentTerms(id={self.id}, code={self.code!r}, "
            f"net_days={self.net_days})>"
        )
