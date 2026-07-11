from dataclasses import dataclass
from enum import Enum
from typing import FrozenSet

from s2p_edge_core.supplier.enums import SupplierStatus, BlockScope, BlockType


class EffectiveStateType(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    BLOCKED = "BLOCKED"
    DELETED = "DELETED"


@dataclass(frozen=True)
class EffectiveSupplierState:
    state: EffectiveStateType
    active_block_scopes: FrozenSet[BlockScope]
    active_block_types: FrozenSet[BlockType]
    status: SupplierStatus

    def is_active(self) -> bool:
        return self.state == EffectiveStateType.ACTIVE

    def is_blocked(self) -> bool:
        return self.state == EffectiveStateType.BLOCKED

    def is_inactive(self) -> bool:
        return self.state == EffectiveStateType.INACTIVE

    def is_deleted_state(self) -> bool:
        return self.state == EffectiveStateType.DELETED

    def blocks_procurement(self) -> bool:
        return BlockScope.PROCUREMENT in self.active_block_scopes or BlockScope.ALL in self.active_block_scopes

    def blocks_payment(self) -> bool:
        return BlockScope.PAYMENT in self.active_block_scopes or BlockScope.ALL in self.active_block_scopes
