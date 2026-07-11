"""Supplier domain package exports."""

from s2p_edge_core.supplier.enums import SupplierStatus, MergeSource, LifecycleStatus, BlockType, BlockScope, SupplierAction
from s2p_edge_core.supplier.errors import SupplierErrorCodes
from s2p_edge_core.supplier.validation import ValidationError, ValidationResult
from s2p_edge_core.supplier.blocks import SupplierBlock
from s2p_edge_core.supplier.value_objects import EffectiveStateType, EffectiveSupplierState
from s2p_edge_core.supplier.aggregate import Supplier
from s2p_edge_core.supplier.policy import SupplierValidationPolicy, DefaultSupplierValidationPolicy, is_supplier_eligible_for_procurement

__all__ = [
    "LifecycleStatus",
    "BlockType",
    "BlockScope",
    "SupplierAction",
    "SupplierErrorCodes",
    "ValidationError",
    "ValidationResult",
    "SupplierBlock",
    "EffectiveStateType",
    "EffectiveSupplierState",
    "Supplier",
    "SupplierValidationPolicy",
    "DefaultSupplierValidationPolicy",
]
