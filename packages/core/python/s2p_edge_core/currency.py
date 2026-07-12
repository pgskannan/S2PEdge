from datetime import datetime
import uuid

import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from s2p_edge_core.base import Base


class Currency(Base):
    __tablename__ = "currencies"

    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="ux_currencies_per_tenant"),
        CheckConstraint("length(code) = 3", name="ck_currencies_code_len_3"),
        Index("ix_currencies_tenant_code", "tenant_id", "code"),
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
        ForeignKey("core.tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code = Column(String(3), nullable=False)
    name = Column(String(50), nullable=False)
    symbol = Column(String(5), nullable=True)
    is_base = Column(Boolean, nullable=False, server_default=sa.text("false"))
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
        nullable=False,
    )

    tenant = relationship("Tenant")
