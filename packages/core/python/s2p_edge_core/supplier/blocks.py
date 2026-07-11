from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from s2p_edge_core.supplier.enums import BlockType, BlockScope


@dataclass
class SupplierBlock:
    block_type: BlockType
    block_scope: BlockScope
    reason_code: Optional[str] = None
    blocked_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    blocked_by: Optional[str] = None
    is_active: bool = True
    db_id: Optional[UUID] = None  # Set when loaded from database

    def deactivate(self) -> None:
        """Deactivate the block so it no longer applies."""
        self.is_active = False
