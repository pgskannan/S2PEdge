"""
Audit log — append-only, cross-schema change tracking.

Intentionally NOT SCD2-versioned: each row represents a single point-in-time
event, so effective_from/effective_to/is_current would have no semantic
meaning. The audit schema is kept separate from core to allow independent
retention policies and access controls.
"""

from uuid import uuid4
from datetime import datetime, timezone

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from s2p_edge_core.base import Base


class AuditLog(Base):
    """Append-only record of data changes across all schemas."""

    __tablename__ = "audit_log"

    __table_args__ = (
        Index("ix_audit_log_tenant_created", "tenant_id", "created_at"),
        Index("ix_audit_log_entity", "entity_schema", "entity_table", "entity_id"),
        {"schema": "audit"},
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
    entity_schema = Column(String(50), nullable=False)  # e.g. "core"
    entity_table = Column(String(50), nullable=False)   # e.g. "suppliers"
    entity_id = Column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
    )
    action = Column(
        String(10),
        nullable=False,
        comment="CREATE | UPDATE | DELETE",
    )
    actor_user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.users.id", ondelete="SET NULL"),
        nullable=True,
    )
    # JSONB snapshot of the change (Postgres) with JSON fallback for other dialects
    changes = Column(
        JSON()
        .with_variant(JSONB, "postgresql"),
        nullable=True,
        comment='{"before": {...}, "after": {...}}',
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    tenant = relationship("Tenant")
    actor = relationship(
        "User",
        foreign_keys=[actor_user_id],
    )

    def __repr__(self) -> str:
        return (
            f"<AuditLog(id={self.id}, tenant_id={self.tenant_id}, "
            f"entity={self.entity_schema}.{self.entity_table}, "
            f"action={self.action})>"
        )
