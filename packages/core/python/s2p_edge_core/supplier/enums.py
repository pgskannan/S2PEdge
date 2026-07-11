from enum import Enum


class SupplierStatus(str, Enum):
    DRAFT = "Draft"
    ACTIVE = "Active"
    BLOCKED = "Blocked"
    INACTIVE = "Inactive"
    MERGED = "Merged"
    DELETED = "Deleted"


class MergeSource(str, Enum):
    RECORDED = "RECORDED"
    HISTORICAL_UNKNOWN = "HISTORICAL_UNKNOWN"


class BlockType(str, Enum):
    COMMERCIAL = "COMMERCIAL"
    COMPLIANCE = "COMPLIANCE"


class BlockScope(str, Enum):
    PROCUREMENT = "PROCUREMENT"
    PAYMENT = "PAYMENT"
    ALL = "ALL"


class SupplierAction(str, Enum):
    PROCUREMENT = "PROCUREMENT"
    INVOICE_POSTING = "INVOICE_POSTING"
    PAYMENT = "PAYMENT"


# Backward-compat alias — will be removed after consumer rewiring (Prompt 2).
# New code should use SupplierStatus instead.
LifecycleStatus = SupplierStatus
