"""Address model for the core schema.

Migrated from ProcuraAI's public.addresses (legacy model in
app/db/models/address.py) with two changes:

  • valid_from / valid_to  →  effective_from / effective_to  (SCD2 naming)
  • is_current added       —  follows the SCD2 column pattern every
                              other core dimension table now uses.

The `active` column is kept as-is — it serves a distinct purpose
(soft-disable an address without versioning) from the SCD2 `is_current`
flag.  The unique constraint uq_active_address_per_usage continues
to guard against duplicate active addresses per usage type; it does
not include is_current, and that is deliberate (see the TODO in
20260713_add_org_supplier_scd2 about deferring partial-unique-on-
is_current indexes until real SCD2 versioning is implemented).
"""

from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from s2p_edge_core.base import Base


class Address(Base):
    __tablename__ = "addresses"

    __table_args__ = (
        CheckConstraint(
            "entity_type IN ('SUPPLIER', 'USER', 'TENANT')",
            name="chk_address_entity_type",
        ),
        CheckConstraint(
            "usage_type IN ('SHIP_TO', 'BILL_TO', 'REMIT_TO', 'HEAD_OFFICE')",
            name="chk_address_usage_type",
        ),
        UniqueConstraint(
            "entity_type",
            "entity_id",
            "usage_type",
            "active",
            name="uq_active_address_per_usage",
        ),
        {"schema": "core"},
    )

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    tenant_id = Column(
        UUID(as_uuid=True),
        sa.ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    entity_type = Column(String(50), nullable=False)
    entity_id = Column(UUID(as_uuid=True), nullable=False)
    usage_type = Column(String(50), nullable=False)

    line1 = Column(String(255), nullable=False)
    line2 = Column(String(255), nullable=True)
    city = Column(String(100), nullable=False)
    state = Column(String(100), nullable=True)
    postal_code = Column(String(20), nullable=False)
    country = Column(String(100), nullable=False)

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
        server_default=sa.text("true"),
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # — relationships -------------------------------------------------------
    tenant = relationship("Tenant")
