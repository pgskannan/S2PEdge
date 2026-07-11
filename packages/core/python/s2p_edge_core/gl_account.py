from uuid import uuid4
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from s2p_edge_core.base import Base


class GLAccount(Base):
    __tablename__ = "gl_accounts"

    __table_args__ = (
        UniqueConstraint("tenant_id", "company_code_id", "code", name="ux_gl_account_per_tenant_company"),
        {"schema": "core"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code = Column(String(30), nullable=False)
    name = Column(String(150), nullable=False)
    type = Column(String(20), nullable=False)

    company_code_id = Column(UUID(as_uuid=True), ForeignKey("core.company_codes.id"), nullable=False)

    active = Column(Boolean, nullable=False, default=True)

    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    tenant = relationship("Tenant")
    company_code = relationship("CompanyCode")
