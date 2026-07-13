from uuid import uuid4

from datetime import datetime

from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint, Index, Boolean, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, validates

from s2p_edge_core.base import Base


class UnitOfMeasure(Base):
    __tablename__ = "unit_of_measure"

    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="ux_uom_per_tenant"),
        Index(
            "ix_uom_tenant_code_lower",
            "tenant_id",
            func.lower(text("code")),
            unique=True,
        ),
        {"schema": "core"},
    )

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        nullable=False,
    )

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code = Column(String(5), nullable=False, index=True)
    description = Column(String(100), nullable=True)

    # SCD2 / audit columns — added to the ORM this session, matching what
    # 20260713_harden_currencies_uom added physically (that migration's
    # docstring is corrected: these were never declared here before, not a
    # case of the ORM already having them and the physical table lagging).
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
        server_default=text("true"),
    )

    created_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        server_default=func.now(),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    tenant = relationship("Tenant")

    @validates("code")
    def normalize_code(self, key, value):
        if value:
            return value.upper().strip()
        return value
