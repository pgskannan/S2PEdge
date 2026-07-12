"""GL account mapping models for commodity-to-GL account resolution."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from s2p_edge_core.base import Base


class GLMapping(Base):
    """Commodity to GL account mapping with priority-based resolution."""
    __tablename__ = "gl_mappings"

    __table_args__ = (
        UniqueConstraint("tenant_id", "commodity_id", "company_code_id", "priority", name="ux_gl_mapping_uniqueness"),
        Index("ix_gl_mapping_commodity_company", "commodity_id", "company_code_id"),
        Index("ix_gl_mapping_tenant_priority", "tenant_id", "priority"),
        {"schema": "core"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False)
    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    commodity_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.commodity_codes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    company_code_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.company_codes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    gl_account_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.gl_accounts.id", ondelete="RESTRICT"),
        nullable=False,
    )
    priority = Column(Integer, nullable=False, default=0)
    effective_date = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    expiry_date = Column(DateTime(timezone=True), nullable=True)
    notes = Column(String(500), nullable=True)
    is_active = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    created_by = Column(UUID(as_uuid=True), ForeignKey("core.users.id"), nullable=True)
    updated_by = Column(UUID(as_uuid=True), ForeignKey("core.users.id"), nullable=True)

    tenant = relationship("Tenant")
    commodity = relationship("CommodityCode")
    company_code = relationship("CompanyCode")
    gl_account = relationship("GLAccount")
    versions = relationship("GLMappingVersion", back_populates="mapping", cascade="all, delete-orphan")
    audit_logs = relationship("GLMappingAuditLog", back_populates="mapping", cascade="all, delete-orphan")


class GLMappingVersion(Base):
    """Version history for GL mappings (effective dating)."""
    __tablename__ = "gl_mapping_versions"

    __table_args__ = (
        Index("ix_gl_mapping_version_tenant_effective", "tenant_id", "effective_date"),
        {"schema": "core"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False)
    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    mapping_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.gl_mappings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    effective_date = Column(DateTime(timezone=True), nullable=False)
    expiry_date = Column(DateTime(timezone=True), nullable=True)
    gl_account_id = Column(UUID(as_uuid=True), nullable=False)
    priority = Column(Integer, nullable=False)
    is_active = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    created_by = Column(UUID(as_uuid=True), ForeignKey("core.users.id"), nullable=True)
    change_reason = Column(String(255), nullable=True)

    tenant = relationship("Tenant")
    mapping = relationship("GLMapping", back_populates="versions")


class GLMappingAuditLog(Base):
    """Audit trail for GL mapping changes."""
    __tablename__ = "gl_mapping_audit_logs"

    __table_args__ = (
        Index("ix_gl_mapping_audit_tenant_timestamp", "tenant_id", "created_at"),
        {"schema": "core"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False)
    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    mapping_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.gl_mappings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    action = Column(String(50), nullable=False)
    old_values = Column(Text, nullable=True)
    new_values = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    created_by = Column(UUID(as_uuid=True), ForeignKey("core.users.id"), nullable=True)

    tenant = relationship("Tenant")
    mapping = relationship("GLMapping", back_populates="audit_logs")
