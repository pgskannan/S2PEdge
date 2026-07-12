from __future__ import annotations

import uuid

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from s2p_edge_core.base import Base


class ShipToLocation(Base):
    __tablename__ = "ship_to_locations"

    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="ux_ship_to_location_per_tenant"),
        {"schema": "core"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    code = Column(String(20), nullable=False)
    name = Column(String(200), nullable=False)

    location_type = Column(String(50), nullable=True)

    company_code_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.company_codes.id"),
        nullable=False,
    )
    address_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.addresses.id"),
        nullable=True,
    )

    is_active = Column(Boolean, nullable=False, default=True)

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


class SupplierLocation(Base):
    __tablename__ = "supplier_locations"

    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "supplier_id",
            "code",
            name="ux_supplier_location_per_supplier",
        ),
        {"schema": "core"},
    )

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
        index=True,
    )

    code = Column(String(20), nullable=False)
    name = Column(String(200), nullable=False)

    address_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.addresses.id"),
        nullable=True,
    )

    is_active = Column(Boolean, nullable=False, default=True)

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


Index("ix_supplier_location_supplier", SupplierLocation.tenant_id, SupplierLocation.supplier_id)

class SupplierOrderingMethod(Base):
    __tablename__ = "supplier_ordering_methods"

    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "supplier_location_id",
            "method",
            name="ux_supplier_ordering_method_per_location",
        ),
        {"schema": "core"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    supplier_location_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.supplier_locations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    method = Column(
        Enum(
            "EMAIL",
            "EDI",
            "PUNCHOUT",
            "API",
            "PORTAL",
            "MANUAL",
            name="supplier_ordering_method_enum",
        ),
        nullable=False,
    )

    email = Column(String(200), nullable=True)
    edi_identifier = Column(String(100), nullable=True)
    punchout_url = Column(Text, nullable=True)
    api_endpoint = Column(Text, nullable=True)

    is_default = Column(Boolean, nullable=False, default=False)
    is_active = Column(Boolean, nullable=False, default=True)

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


class SupplierContact(Base):
    __tablename__ = "supplier_contacts"
    __table_args__ = {"schema": "core"}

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
        index=True,
    )

    name = Column(String(200), nullable=False)
    contact_type = Column(String(50), nullable=False)
    email = Column(String(200), nullable=True)
    phone = Column(String(50), nullable=True)
    role = Column(String(50), nullable=True)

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


Index("ix_supplier_contact_supplier", SupplierContact.tenant_id, SupplierContact.supplier_id)

class SupplierBankAccount(Base):
    __tablename__ = "supplier_bank_accounts"
    __table_args__ = {"schema": "core"}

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
        index=True,
    )

    bank_name = Column(String(200), nullable=False)
    account_number = Column(String(100), nullable=False)
    routing_number = Column(String(50), nullable=True)
    iban = Column(String(50), nullable=True)
    swift = Column(String(50), nullable=True)
    currency_code = Column(
        String(3),
        ForeignKey("core.currencies.code"),
        nullable=False,
    )
    is_default = Column(Boolean, nullable=False, default=False)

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


Index("ix_supplier_bank_supplier", SupplierBankAccount.tenant_id, SupplierBankAccount.supplier_id)


class SupplierTaxInformation(Base):
    __tablename__ = "supplier_tax_information"
    __table_args__ = {"schema": "core"}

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
        index=True,
    )

    tax_type = Column(String(50), nullable=False)
    tax_identifier = Column(String(100), nullable=False)
    country = Column(String(50), nullable=False)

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


class SupplierCategory(Base):
    __tablename__ = "supplier_categories"

    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "supplier_id",
            "commodity_code_id",
            name="ux_supplier_category_per_supplier",
        ),
        {"schema": "core"},
    )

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
        index=True,
    )

    commodity_code_id = Column(
        UUID(as_uuid=True),
        ForeignKey("core.commodity_codes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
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
