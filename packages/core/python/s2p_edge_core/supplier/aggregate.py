from dataclasses import dataclass, field, InitVar
from datetime import datetime, timezone
from typing import List, Optional, Dict, Set
from uuid import UUID

from s2p_edge_core.supplier.enums import SupplierStatus, MergeSource, BlockScope, BlockType
from s2p_edge_core.supplier.blocks import SupplierBlock
from s2p_edge_core.supplier.value_objects import EffectiveStateType, EffectiveSupplierState


# ── Domain Events ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class SupplierActivated:
    supplier_id: UUID
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

@dataclass(frozen=True)
class SupplierBlocked:
    supplier_id: UUID
    block_type: BlockType
    block_scope: BlockScope
    reason: Optional[str] = None
    reason_code: Optional[str] = None
    blocked_by: Optional[str] = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

@dataclass(frozen=True)
class SupplierUnblocked:
    supplier_id: UUID
    block_type: BlockType
    block_scope: BlockScope
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

@dataclass(frozen=True)
class SupplierDeactivated:
    supplier_id: UUID
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

@dataclass(frozen=True)
class SupplierDeleted:
    supplier_id: UUID
    deleted_by: Optional[str] = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

@dataclass(frozen=True)
class SupplierRestored:
    supplier_id: UUID
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

@dataclass(frozen=True)
class SupplierMerged:
    source_id: UUID
    target_id: UUID
    reason: Optional[str] = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


# ── Aggregate ────────────────────────────────────────────────────────────────

@dataclass
class Supplier:
    id: UUID
    tenant_id: UUID
    supplier_code: str
    psid: Optional[str]
    legal_name: str
    status: SupplierStatus = SupplierStatus.DRAFT
    _blocks: List[SupplierBlock] = field(default_factory=list)
    # _legal_entities maps legal_entity_id -> is_active (bool)
    _legal_entities: Dict[UUID, bool] = field(default_factory=dict)
    # Merge tracking
    merged_into_supplier_id: Optional[UUID] = None
    merge_source: Optional[MergeSource] = None
    merged_at: Optional[datetime] = None
    # Soft-delete tracking
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[str] = None
    # Accept version as init-only var and store as internal `_version`.
    version: InitVar[int] = 1
    _version: int = field(init=False, repr=False, default=1)
    # In-memory domain events (not published — no event bus exists yet)
    _events: List = field(default_factory=list)

    def __post_init__(self, version: int):
        try:
            self._version = int(version) if version is not None else 1
        except Exception:
            self._version = 1

    @property
    def version(self) -> int:
        return self._version

    # ── Guard ────────────────────────────────────────────────────────────────

    def _guard_while_blocked(self, method_name: str) -> None:
        """No transition permitted while Blocked except unblock()."""
        if self.status == SupplierStatus.BLOCKED:
            raise ValueError(
                f"Cannot change lifecycle while blocked. "
                f"Called {method_name}() on supplier {self.id} which is Blocked."
            )

    # ── State queries ────────────────────────────────────────────────────────

    def effective_status(self) -> EffectiveSupplierState:
        active_blocks = [b for b in self._blocks if getattr(b, "is_active", False)]
        active_scopes = frozenset(b.block_scope for b in active_blocks)
        active_types = frozenset(b.block_type for b in active_blocks)

        if self.status in (SupplierStatus.DELETED, SupplierStatus.MERGED):
            state = EffectiveStateType.DELETED
        elif active_blocks or self.status == SupplierStatus.BLOCKED:
            state = EffectiveStateType.BLOCKED
        elif self.status == SupplierStatus.INACTIVE:
            state = EffectiveStateType.INACTIVE
        elif self.status == SupplierStatus.DRAFT:
            state = EffectiveStateType.INACTIVE  # Draft is effectively inactive
        else:
            state = EffectiveStateType.ACTIVE

        return EffectiveSupplierState(
            state=state,
            active_block_scopes=active_scopes,
            active_block_types=active_types,
            status=self.status,
        )

    def get_effective_state_type(self) -> EffectiveStateType:
        return self.effective_status().state

    def get_effective_state(self) -> EffectiveSupplierState:
        return self.effective_status()

    @property
    def legal_entities(self) -> Dict[UUID, bool]:
        return dict(self._legal_entities)

    @property
    def active_blocks(self) -> List[SupplierBlock]:
        return [b for b in self._blocks if b.is_active]

    @property
    def all_blocks(self) -> List[SupplierBlock]:
        return list(self._blocks)

    # ── Lifecycle transitions ────────────────────────────────────────────────

    def activate(self) -> None:
        """Draft -> Active or Inactive -> Active."""
        self._guard_while_blocked("activate")

        if self.status in (SupplierStatus.DRAFT, SupplierStatus.INACTIVE):
            self.status = SupplierStatus.ACTIVE
            self._events.append(SupplierActivated(supplier_id=self.id))
        elif self.status == SupplierStatus.ACTIVE:
            pass  # no-op
        else:
            raise ValueError(
                f"Cannot activate supplier {self.id} with status {self.status.value}. "
                f"Only Draft or Inactive suppliers can be activated."
            )

    def deactivate(self) -> None:
        """Active -> Inactive."""
        self._guard_while_blocked("deactivate")

        if self.status == SupplierStatus.ACTIVE:
            self.status = SupplierStatus.INACTIVE
            self._events.append(SupplierDeactivated(supplier_id=self.id))
        elif self.status == SupplierStatus.INACTIVE:
            pass  # no-op
        else:
            raise ValueError(
                f"Cannot deactivate supplier {self.id} with status {self.status.value}. "
                f"Only Active suppliers can be deactivated."
            )

    def block(self, block_type: BlockType, block_scope: BlockScope,
              reason: Optional[str] = None, reason_code: Optional[str] = None,
              blocked_by: Optional[str] = None) -> None:
        """Active -> Blocked (or add another block while already Blocked).

        ── Idempotency contract (confirmed business-owner decision July 2026) ──
        Calling block() with the SAME (block_type, block_scope) on a supplier
        that already has an ACTIVE block of that (type, scope) is a SILENT
        NO-OP. No duplicate block is created, no exception is raised.

        Business reasoning: repeated identical block requests occur naturally
        from retry logic, message-queue redelivery, or idempotent API calls.
        Rejecting them with ValueError would force every upstream caller to
        check for duplicate blocks before calling block(), which is error-
        prone and unnecessary. The domain guarantees that at most one active
        block of any given (type, scope) exists on a supplier.

        Calling block() with a DIFFERENT (type, scope) while already Blocked
        IS permitted — it appends the new block alongside existing ones.
        The supplier remains in Blocked state; no transition occurs.
        ────────────────────────────────────────────────────────────────────────

        The _guard_while_blocked guard is intentionally NOT applied here:
        adding additional blocks while already Blocked is benign (the supplier
        is already blocked for procurement purposes) and the idempotency
        contract above prevents duplicates.
        """
        if self.status not in (SupplierStatus.ACTIVE, SupplierStatus.BLOCKED):
            raise ValueError(
                f"Cannot block supplier {self.id} with status {self.status.value}. "
                f"Only Active suppliers can be blocked."
            )

        # Create the block entry
        existing = [b for b in self._blocks if b.block_type == block_type and b.block_scope == block_scope and b.is_active]
        if not existing:
            self._blocks.append(
                SupplierBlock(
                    block_type=block_type,
                    block_scope=block_scope,
                    reason_code=reason_code or reason,
                    blocked_by=blocked_by,
                )
            )

        # If this is an ALL-scope block or the first block, transition state
        if block_scope == BlockScope.ALL or not existing:
            self.status = SupplierStatus.BLOCKED
            self._events.append(SupplierBlocked(
                supplier_id=self.id,
                block_type=block_type,
                block_scope=block_scope,
                reason=reason,
                reason_code=reason_code,
                blocked_by=blocked_by,
            ))

    def unblock(self, block_type: BlockType, block_scope: BlockScope) -> None:
        """Blocked -> Active (if no more active blocks). Deactivates the specified block."""
        found = False
        for b in self._blocks:
            if b.block_type == block_type and b.block_scope == block_scope and b.is_active:
                b.deactivate()
                found = True

        if not found:
            return  # no-op if block doesn't exist

        self._events.append(SupplierUnblocked(
            supplier_id=self.id,
            block_type=block_type,
            block_scope=block_scope,
        ))

        # If no more active blocks, transition back to Active
        if not any(getattr(b, "is_active", False) for b in self._blocks):
            self.status = SupplierStatus.ACTIVE

    def soft_delete(self, deleted_by: Optional[str] = None) -> None:
        """Active/Blocked/Inactive -> Deleted."""
        self._guard_while_blocked("soft_delete")

        if self.status in (SupplierStatus.ACTIVE, SupplierStatus.INACTIVE, SupplierStatus.BLOCKED, SupplierStatus.DRAFT):
            self.status = SupplierStatus.DELETED
            self.deleted_at = datetime.now(timezone.utc)
            self.deleted_by = deleted_by
            self._events.append(SupplierDeleted(
                supplier_id=self.id,
                deleted_by=deleted_by,
            ))
        elif self.status == SupplierStatus.DELETED:
            pass  # no-op
        else:
            raise ValueError(
                f"Cannot delete supplier {self.id} with status {self.status.value}."
            )

    def restore(self) -> None:
        """Deleted -> Active. Explicit/manual only, no auto-restore."""
        if self.status == SupplierStatus.DELETED:
            self.status = SupplierStatus.ACTIVE
            self.deleted_at = None
            self.deleted_by = None
            self._events.append(SupplierRestored(supplier_id=self.id))
        else:
            raise ValueError(
                f"Cannot restore supplier {self.id} with status {self.status.value}. "
                f"Only Deleted suppliers can be restored."
            )

    def merge_into(self, target_supplier_id: UUID, reason: Optional[str] = None,
                   target_supplier_status: Optional[SupplierStatus] = None) -> None:
        """Active/Blocked/Inactive -> Merged.

        Validates the target is a valid supplier (exists, not Deleted, not Merged,
        not Draft, not self) before performing the merge. The caller must pass
        the target supplier's current status for validation.
        """
        self._guard_while_blocked("merge_into")

        if self.status in (SupplierStatus.DELETED, SupplierStatus.MERGED):
            raise ValueError(
                f"Cannot merge supplier {self.id} with status {self.status.value}."
            )

        # Self-merge guard
        if target_supplier_id == self.id:
            raise ValueError("Cannot merge a supplier into itself.")

        # Target validation (caller provides target_status from its DB lookup)
        if target_supplier_status in (SupplierStatus.DELETED, SupplierStatus.MERGED, SupplierStatus.DRAFT):
            raise ValueError(
                f"Cannot merge into target supplier {target_supplier_id} "
                f"with status {target_supplier_status.value}. "
                f"Target must be Active or Inactive."
            )
        if target_supplier_status is None:
            raise ValueError(f"Target supplier {target_supplier_id} does not exist.")

        self.status = SupplierStatus.MERGED
        self.merged_into_supplier_id = target_supplier_id
        self.merge_source = MergeSource.RECORDED
        self.merged_at = datetime.now(timezone.utc)
        self._events.append(SupplierMerged(
            source_id=self.id,
            target_id=target_supplier_id,
            reason=reason,
        ))

    # ── Profile methods ──────────────────────────────────────────────────────

    def set_legal_entity_status(self, legal_entity_id: UUID, is_active: bool) -> None:
        self._legal_entities[legal_entity_id] = is_active

    def is_active_for_entity(self, legal_entity_id: Optional[UUID]) -> bool:
        """Entity-aware active check: status must be Active and entity must be active."""
        if self.status != SupplierStatus.ACTIVE:
            return False
        if legal_entity_id is None:
            return True
        return self._legal_entities.get(legal_entity_id, True)
