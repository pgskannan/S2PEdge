from sqlalchemy import Column, ForeignKey, Boolean, DateTime, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from s2p_edge_core.base import Base


class SupplierCompanyData(Base):
    __tablename__ = "supplier_company_data"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    supplier_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.suppliers.id", ondelete="CASCADE"),
        nullable=False,
    )

    company_code_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.company_codes.id", ondelete="CASCADE"),
        nullable=False,
    )

    payment_terms_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.payment_terms.id", ondelete="RESTRICT"),
        nullable=False,
    )

    default_gl_account_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.gl_accounts.id"),
        nullable=True,
    )

    default_cost_center_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.cost_centers.id"),
        nullable=True,
    )

    active = Column(Boolean, nullable=False, default=True)

    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint(
            "supplier_id",
            "company_code_id",
            name="uq_supplier_company",
        ),
        {"schema": "core"},
    )

    tenant = relationship("Tenant")
    supplier = relationship("Supplier", backref="company_data")
    payment_terms = relationship("PaymentTerms")
