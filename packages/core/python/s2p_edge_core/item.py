"""
Item model — purchasable products and services.
Each item belongs to a tenant and may be classified under a category.
"""

from uuid import uuid4
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from s2p_edge_core.base import Base


class Category(Base):
    """
    Category — hierarchical grouping for items / commodities.
    """

    __tablename__ = "categories"

    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="ux_category_per_tenant"),
        Index("ix_category_parent", "parent_id"),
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
    code = Column(String(50), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    parent_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.categories.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_active = Column(Boolean, default=True, nullable=False)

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

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    parent = relationship(
        "Category",
        remote_side=[id],
        backref="subcategories",
        foreign_keys=[parent_id],
    )

    def __repr__(self) -> str:
        return (
            f"<Category(id={self.id}, code={self.code!r}, "
            f"name={self.name!r}, is_active={self.is_active})>"
        )


class Item(Base):
    """
    Item — a purchasable product or service within a tenant.
    """

    __tablename__ = "items"

    __table_args__ = (
        UniqueConstraint("tenant_id", "sku", name="ux_item_sku_per_tenant"),
        Index("ix_item_category", "category_id"),
        Index("ix_item_commodity_code", "commodity_code_id"),
        Index("ix_item_unit_of_measure", "unit_of_measure_id"),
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
    sku = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    category_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    commodity_code_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.commodity_codes.id", ondelete="SET NULL"),
        nullable=True,
    )
    unit_of_measure_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.unit_of_measure.id", ondelete="RESTRICT"),
        nullable=True,
    )
    is_active = Column(Boolean, default=True, nullable=False)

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

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    tenant = relationship("Tenant")
    category = relationship("Category")
    commodity_code = relationship("CommodityCode")

    def __repr__(self) -> str:
        return (
            f"<Item(id={self.id}, sku={self.sku!r}, "
            f"name={self.name!r}, is_active={self.is_active})>"
        )
