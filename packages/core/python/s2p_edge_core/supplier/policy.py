from typing import Optional, Protocol
from uuid import UUID

from s2p_edge_core.supplier.aggregate import Supplier
from s2p_edge_core.supplier.validation import ValidationError, ValidationResult
from s2p_edge_core.supplier.errors import SupplierErrorCodes
from s2p_edge_core.supplier.enums import SupplierStatus, SupplierAction
from s2p_edge_core.supplier.value_objects import EffectiveStateType


# ── Shared eligibility check (callable from ORM-only and aggregate paths) ────

def is_supplier_eligible_for_procurement(
    *,
    status: SupplierStatus,
    has_active_block: bool = False,
) -> bool:
    """Pure predicate: can this supplier have new PO/PR created against it?

    Callsites:
      - DefaultSupplierValidationPolicy.validate() (aggregate path)
      - PO/PR creation routes (ORM-only path, no full aggregate hydration needed)

    Eligibility requires:
      - status == Active
      - no active block
    """
    return status == SupplierStatus.ACTIVE and not has_active_block


# ── Validation policy ────────────────────────────────────────────────────────

class SupplierValidationPolicy(Protocol):
    def validate(self, supplier: Supplier, action: SupplierAction, legal_entity_id: Optional[UUID] = None) -> ValidationResult:
        ...


class DefaultSupplierValidationPolicy:
    """Default policy implementing layered dominance and scoped block rules.

    Layers (in order of precedence):
      - Structural (DELETED, INACTIVE)
      - Contextual (legal entity inactive)
      - Governance (blocks: ALL, scoped)
    """

    def validate(self, supplier: Supplier, action: SupplierAction, legal_entity_id: Optional[UUID] = None) -> ValidationResult:
        # Structural — status-based checks only (blocks are Governance, checked later)
        if supplier.status in (SupplierStatus.DELETED, SupplierStatus.MERGED):
            return ValidationResult.failure([ValidationError(SupplierErrorCodes.SUPPLIER_DELETED, "Supplier is deleted")])
        if supplier.status == SupplierStatus.INACTIVE:
            return ValidationResult.failure([ValidationError(SupplierErrorCodes.SUPPLIER_INACTIVE, "Supplier is inactive")])
        if supplier.status == SupplierStatus.DRAFT:
            return ValidationResult.failure([ValidationError(SupplierErrorCodes.SUPPLIER_INACTIVE, "Supplier is in draft")])

        # Contextual: legal entity
        if legal_entity_id is not None:
            is_active_entity = supplier._legal_entities.get(legal_entity_id, True)
            if not is_active_entity:
                return ValidationResult.failure([ValidationError(SupplierErrorCodes.LEGAL_ENTITY_INACTIVE, "Legal entity is inactive")])

        # Governance: blocks
        eff = supplier.effective_status()
        # ALL-scoped block dominates
        if eff.is_blocked() and ("ALL" in {s.name for s in eff.active_block_scopes}):
            return ValidationResult.failure([ValidationError(SupplierErrorCodes.SUPPLIER_BLOCKED_ALL, "Supplier blocked for all activities")])

        # Scoped blocks depending on action
        if action == SupplierAction.PROCUREMENT:
            if eff.blocks_procurement():
                return ValidationResult.failure([ValidationError(SupplierErrorCodes.SUPPLIER_BLOCKED_PROCUREMENT, "Supplier blocks procurement")])
        if action in (SupplierAction.PAYMENT, SupplierAction.INVOICE_POSTING):
            if eff.blocks_payment():
                return ValidationResult.failure([ValidationError(SupplierErrorCodes.SUPPLIER_BLOCKED_PAYMENT, "Supplier blocks payment-related activities")])

        return ValidationResult.success()
