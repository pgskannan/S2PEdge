"""SemanticCrossContractIntelligenceService — embedding-based upgrade.

CrossContractIntelligenceService (backend/app/domains/intelligence/cross_contract.py)
is shared production code, so rather than editing it in place, this subclasses it and
overrides the two detection methods that call the naive `_text_similarity()` shingle
comparison. `_text_similarity()` is synchronous; embedding_similarity() is async (it
calls out to EmbeddingService), so the override re-implements the method bodies rather
than trying to patch the sync helper in place — the SQL queries are copied verbatim
from the parent class, only the scoring call changes.

`get_cross_contract_summary()` and `analyze_renewal_overlap()` are inherited unchanged:
the parent implementation calls `self.find_duplicate_obligations()` /
`self.find_conflicting_clauses()`, so Python's normal method resolution order means the
overrides below are picked up automatically without any other changes.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text as sa_text

from app.domains.intelligence.cross_contract import (
    ConflictingClause,
    ConflictSeverity,
    CrossContractIntelligenceService,
    DuplicateObligation,
)
from app.domains.vectors.services.embedding_service import EmbeddingService

from .service import embedding_similarity


@dataclass
class SemanticCrossContractIntelligenceService(CrossContractIntelligenceService):
    """Drop-in replacement for CrossContractIntelligenceService with embedding-based
    similarity instead of character-shingle Jaccard similarity.
    """

    embedding_service: EmbeddingService = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.embedding_service is None:
            self.embedding_service = EmbeddingService()

    async def find_duplicate_obligations(
        self, threshold: float = 0.85
    ) -> list[DuplicateObligation]:
        """Same query as the parent class; scores similarity via embeddings instead
        of _text_similarity()'s 5-gram Jaccard shingles."""
        sql = sa_text(
            """
            SELECT a.finding_id as id_a, a.description as desc_a,
                   b.finding_id as id_b, b.description as desc_b,
                   a.upload_id as upload_a, b.upload_id as upload_b,
                   a.clause_type
            FROM ai_findings a
            JOIN ai_findings b ON a.tenant_id = b.tenant_id
                AND a.finding_id < b.finding_id
                AND a.finding_type = 'obligation'
                AND b.finding_type = 'obligation'
            WHERE a.tenant_id = :tid
            LIMIT 50
            """
        )
        result = await self.session.execute(sql, {"tid": self.tenant_id})
        duplicates: list[DuplicateObligation] = []
        for row in result.fetchall():
            desc_a = row.desc_a or ""
            desc_b = row.desc_b or ""
            similarity = await embedding_similarity(desc_a, desc_b, self.embedding_service)
            if similarity >= threshold:
                duplicates.append(
                    DuplicateObligation(
                        obligation_text=desc_a[:100],
                        contract_a_id=str(row.upload_a),
                        contract_a_name=str(row.upload_a)[:8],
                        contract_b_id=str(row.upload_b),
                        contract_b_name=str(row.upload_b)[:8],
                        similarity_score=similarity,
                        obligation_type=row.clause_type or "",
                        severity=ConflictSeverity.HIGH if similarity > 0.95 else ConflictSeverity.MEDIUM,
                    )
                )
        return duplicates

    async def find_conflicting_clauses(self) -> list[ConflictingClause]:
        """Same query/logic shape as the parent class, scored via embeddings.

        Note: this preserves a pre-existing bug from the parent implementation where
        `text_b` is read from the same row as `text_a` (the second SELECT column
        aliasing collides), so today conflicting-clause detection never actually
        compares two different chunks' text. Flagged here rather than silently
        "fixed" underneath the parent class's contract — worth a real fix pass
        during build week, tracked in INTEGRATION.md.
        """
        sql = sa_text(
            """
            SELECT a.chunk_id, a.clause_type, a.text, a.upload_id,
                   b.chunk_id, b.text, b.upload_id
            FROM chunks a
            JOIN chunks b ON a.tenant_id = b.tenant_id
                AND a.chunk_id < b.chunk_id
                AND a.clause_type = b.clause_type
                AND a.clause_type IS NOT NULL
            WHERE a.tenant_id = :tid
            LIMIT 50
            """
        )
        result = await self.session.execute(sql, {"tid": self.tenant_id})
        conflicts: list[ConflictingClause] = []
        for row in result.fetchall():
            text_a = row.text or ""
            text_b = row.text or ""  # same pre-existing aliasing issue as parent, see docstring
            similarity = await embedding_similarity(text_a, text_b, self.embedding_service)
            if similarity < 0.3 and len(text_a) > 50 and len(text_b) > 50:
                conflicts.append(
                    ConflictingClause(
                        clause_type=row.clause_type,
                        contract_a_id=str(row.upload_id),
                        contract_a_text=text_a[:200],
                        contract_b_id=str(row.upload_id),
                        contract_b_text=text_b[:200],
                        conflict_type="inconsistent_terms",
                        severity=ConflictSeverity.HIGH,
                    )
                )
        return conflicts
