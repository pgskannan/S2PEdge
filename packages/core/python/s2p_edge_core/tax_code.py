from datetime import datetime
import uuid

import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from s2p_edge_core.base import Base


class TaxCode(Base):
    __tablename__ = "tax_codes"

    __table_args__ = (
        UniqueConstraint("tenant_id", "code", "effective_from", name="ux_tax_codes_per_tenant"),
        Index("ix_tax_codes_tenant_code", "tenant_id", "code"),
        {"schema": "core"},
    )

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )
    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code = Column(String(20), nullable=False)
    name = Column(String(100), nullable=False)
    rate = Column(Numeric(7, 4), nullable=False)
    jurisdiction_country = Column(String(5), nullable=False)
    jurisdiction_region = Column(String(20), nullable=True)
    is_active = Column(Boolean, nullable=False, server_default=sa.text("true"))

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

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        server_default=func.now(),
        nullable=False,
    )

    tenant = relationship("Tenant")
