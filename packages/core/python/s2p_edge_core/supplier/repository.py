from typing import Protocol

from s2p_edge_core.supplier.aggregate import Supplier


class SupplierRepository(Protocol):
    """Repository protocol for persisting and retrieving suppliers.

    Pure interface; no implementation details.
    """

    def get_by_id(self, supplier_id: str) -> Supplier:
        """Retrieve supplier by ID.

        Args:
            supplier_id: Supplier ID string.

        Returns:
            Supplier aggregate.

        Raises:
            KeyError or similar if supplier not found.
        """
        ...

    def save(self, supplier: Supplier) -> None:
        """Persist supplier state.

        Args:
            supplier: Supplier aggregate to save.
        """
        ...
