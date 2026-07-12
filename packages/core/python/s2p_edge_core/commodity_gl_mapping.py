"""Commodity to GL Account mapping models."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from s2p_edge_core.base import Base


class CommodityGLMapping(Base):
    """Commodity code to GL account mapping with priority and company scope."""
    __tablename__ = "commodity_gl_mappings"

    __table_args__ = (
        UniqueConstraint("tenant_id", "commodity_id", "company_code", "priority", name="ux_gl_mapping_unique"),
        Index("ix_gl_mapping_tenant_commodity", "tenant_id", "commodity_id"),
        Index("ix_gl_mapping_tenant_company", "tenant_id", "company_code"),
        Index("ix_gl_mapping_resolution", "tenant_id", "commodity_id", "company_code", "priority"),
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
    company_code = Column(String(20), nullable=False)
    priority = Column(Integer, nullable=False, default=0)
    gl_account_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.gl_accounts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    description = Column(String(500), nullable=True)
    is_active = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    created_by = Column(UUID(as_uuid=True), ForeignKey("core.users.id"), nullable=True)
    updated_by = Column(UUID(as_uuid=True), ForeignKey("core.users.id"), nullable=True)

    tenant = relationship("Tenant")
    commodity = relationship("CommodityCode")
    gl_account = relationship("GLAccount")
    versions = relationship("CommodityGLMappingVersion", back_populates="mapping", cascade="all, delete-orphan")
    audit_logs = relationship("CommodityGLAuditLog", back_populates="mapping", cascade="all, delete-orphan")


class CommodityGLMappingVersion(Base):
    """Version history for GL mapping changes."""
    __tablename__ = "commodity_gl_mapping_versions"

    __table_args__ = (
        UniqueConstraint("mapping_id", "effective_date", name="ux_gl_mapping_version_effective"),
        Index("ix_gl_mapping_version_tenant", "tenant_id", "effective_date"),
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
        ForeignKey("core.commodity_gl_mappings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    effective_date = Column(DateTime(timezone=True), nullable=False, index=True)
    expiry_date = Column(DateTime(timezone=True), nullable=True)
    commodity_id = Column(UUID(as_uuid=True), nullable=False)
    company_code = Column(String(20), nullable=False)
    priority = Column(Integer, nullable=False)
    gl_account_id = Column(UUID(as_uuid=True), nullable=False)
    description = Column(String(500), nullable=True)
    is_active = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    created_by = Column(UUID(as_uuid=True), ForeignKey("core.users.id"), nullable=True)
    change_reason = Column(String(255), nullable=True)

    tenant = relationship("Tenant")
    mapping = relationship("CommodityGLMapping", back_populates="versions")


class CommodityGLAuditLog(Base):
    """Audit trail for GL mapping changes."""
    __tablename__ = "commodity_gl_audit_logs"

    __table_args__ = (
        Index("ix_gl_audit_tenant_timestamp", "tenant_id", "created_at"),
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
        ForeignKey("core.commodity_gl_mappings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    action = Column(String(50), nullable=False)
    old_values = Column(Text, nullable=True)
    new_values = Column(Text, nullable=True)
    conflict_detected = Column(Integer, default=0, nullable=False)
    conflict_message = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    created_by = Column(UUID(as_uuid=True), ForeignKey("core.users.id"), nullable=True)
    ip_address = Column(String(45), nullable=True)

    tenant = relationship("Tenant")
    mapping = relationship("CommodityGLMapping", back_populates="audit_logs")
