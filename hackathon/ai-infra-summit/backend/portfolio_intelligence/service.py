"""PortfolioIntelligenceAgent — grounded cross-contract Q&A + risk correlation.

New for the AI Infra Summit Hackathon (Sept 2026). Composes three pieces of existing
ContractRiskEdge infrastructure that had never been wired together:

  1. VectorSearchService.hybrid_search()   (backend/app/domains/vectors/services/vector_search_service.py)
     — already portfolio-wide by default (tenant-scoped, not single-document).
  2. CrossContractIntelligenceService      (backend/app/domains/intelligence/cross_contract.py)
     — built, but has no router and is unused anywhere in the codebase today. Used here
     via SemanticCrossContractIntelligenceService (semantic_cross_contract.py), which
     subclasses it to replace naive Jaccard-shingle similarity with real embeddings.
  3. The LLM provider pattern used by ReviewCopilotService (backend/app/domains/ai/copilot.py)
     — reused here for a governed, evidence-grounded answer synthesis call.

Caching: summary() does pairwise comparisons across the tenant's findings/chunks
(inherited from CrossContractIntelligenceService), which does not scale to live,
per-request calls against a real portfolio. A process-local TTL cache is used here as
an MVP; INTEGRATION.md notes this should move to Redis (already in the stack per
docker-compose.yml) for multi-instance deployments.
"""

from __future__ import annotations

import logging
import math
import time
import uuid
from dataclasses import dataclass
from typing import Optional

from sqlalchemy import text as sa_text
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.vectors.services.embedding_service import EmbeddingService, EmptyTextError
from app.domains.vectors.services.vector_search_service import (
    VectorSearchService,
    SearchResult,
)
from app.domains.intelligence.cross_contract import ConflictSeverity
from app.domains.ai.llm import OpenAIProvider, LLMRequest, LLMResponse, llm_registry
from app.config import settings

from .schemas import (
    Citation,
    PortfolioAskRequest,
    PortfolioAskResponse,
    PortfolioSummaryResponse,
    RiskCorrelationItem,
)

logger = logging.getLogger(__name__)

PORTFOLIO_AGENT_SYSTEM_PROMPT = """You are a portfolio-level contract intelligence agent \
for legal and procurement professionals.

You are given:
1. Retrieved contract clauses/chunks from across the tenant's ENTIRE contract portfolio \
(not a single document), each tagged with its source contract.
2. A summary of detected cross-contract risk correlation: duplicate obligations, \
conflicting clauses between contracts, and overlapping renewal windows.

Answer the user's question using ONLY the provided evidence. Cite which contract(s) \
support each claim. If the evidence does not support a confident answer, say so \
explicitly rather than guessing. Prefer identifying patterns ACROSS contracts \
(concentration risk, inconsistent terms with the same vendor, compounding exposure) \
over restating a single clause."""

# ── Semantic similarity (used by semantic_cross_contract.py) ───────────────────

def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


async def embedding_similarity(
    text_a: str, text_b: str, embedding_service: EmbeddingService
) -> float:
    """Semantic similarity via embeddings, replacing the naive shingle-Jaccard approach
    in CrossContractIntelligenceService._text_similarity().

    Drop-in upgrade: same [0.0, 1.0] range, same call signature shape, but scores
    paraphrase/meaning rather than literal character overlap.
    """
    if not text_a or not text_b:
        return 0.0
    try:
        emb_a = await embedding_service.generate_embedding(text_a)
        emb_b = await embedding_service.generate_embedding(text_b)
    except EmptyTextError:
        return 0.0
    return max(0.0, _cosine_similarity(emb_a, emb_b))


# ── Process-local TTL cache for summary() ───────────────────────────────────
# MVP cache; replace with Redis for multi-instance deployments (see docstring above).

_SUMMARY_CACHE_TTL_SECONDS = 300
_summary_cache: dict[str, tuple[float, PortfolioSummaryResponse]] = {}


def _cache_get(tenant_id: str) -> Optional[PortfolioSummaryResponse]:
    entry = _summary_cache.get(tenant_id)
    if not entry:
        return None
    cached_at, value = entry
    if time.monotonic() - cached_at > _SUMMARY_CACHE_TTL_SECONDS:
        _summary_cache.pop(tenant_id, None)
        return None
    return value


def _cache_set(tenant_id: str, value: PortfolioSummaryResponse) -> None:
    _summary_cache[tenant_id] = (time.monotonic(), value)


@dataclass
class PortfolioIntelligenceAgent:
    """Grounded cross-contract Q&A agent, tenant-scoped."""

    session: AsyncSession
    tenant_id: str

    def _vector_search(self) -> VectorSearchService:
        return VectorSearchService(self.session, EmbeddingService())

    def _cross_contract(self):
        # Local import avoids a circular import (semantic_cross_contract imports
        # embedding_similarity from this module).
        from .semantic_cross_contract import SemanticCrossContractIntelligenceService

        return SemanticCrossContractIntelligenceService(
            session=self.session,
            tenant_id=self.tenant_id,
            embedding_service=EmbeddingService(),
        )

    async def _resolve_contract_names(self, upload_ids: list[uuid.UUID]) -> dict[str, str]:
        """Best-effort upload_id -> display name lookup, same pattern SearchService uses."""
        if not upload_ids:
            return {}
        try:
            ids_list = [f"'{uid}'" for uid in {str(u) for u in upload_ids}]
            result = await self.session.execute(
                sa_text(
                    f"""
                    SELECT DISTINCT ON (cr.upload_id)
                        cr.upload_id::text,
                        COALESCE(cr.metadata->>'name', cr.metadata->>'contract_number') AS name
                    FROM contract_reviews cr
                    WHERE cr.upload_id IN ({','.join(ids_list)})
                      AND cr.tenant_id = :tid
                    """
                ),
                {"tid": self.tenant_id},
            )
            return {str(row.upload_id): row.name for row in result.fetchall() if row.name}
        except Exception as exc:
            logger.warning("Contract name resolution failed, falling back to upload_id: %s", exc)
            return {}

    async def summary(self, *, use_cache: bool = True) -> PortfolioSummaryResponse:
        """Cached summary of cross-contract risk correlation (semantic detection)."""
        if use_cache:
            cached = _cache_get(self.tenant_id)
            if cached is not None:
                return cached

        cc = self._cross_contract()
        duplicates = await cc.find_duplicate_obligations()
        conflicts = await cc.find_conflicting_clauses()
        overlaps = await cc.analyze_renewal_overlap()

        findings: list[RiskCorrelationItem] = []
        for d in duplicates[:5]:
            findings.append(
                RiskCorrelationItem(
                    kind="duplicate_obligation",
                    severity=d.severity.value,
                    summary=f"Duplicate obligation ({d.obligation_type or 'general'}): "
                    f"{d.obligation_text}",
                    contract_a=d.contract_a_name,
                    contract_b=d.contract_b_name,
                )
            )
        for c in conflicts[:5]:
            findings.append(
                RiskCorrelationItem(
                    kind="conflicting_clause",
                    severity=c.severity.value,
                    summary=f"Conflicting {c.clause_type} clause: {c.conflict_type}",
                    contract_a=c.contract_a_id,
                    contract_b=c.contract_b_id,
                )
            )
        for o in overlaps[:5]:
            findings.append(
                RiskCorrelationItem(
                    kind="renewal_overlap",
                    severity=ConflictSeverity.MEDIUM.value,
                    summary=f"Renewals within {o.get('gap_days')} days of each other",
                    contract_a=o.get("contract_a"),
                    contract_b=o.get("contract_b"),
                )
            )

        response = PortfolioSummaryResponse(
            duplicate_obligations=len(duplicates),
            conflicting_clauses=len(conflicts),
            renewal_overlaps=len(overlaps),
            top_findings=findings,
        )
        _cache_set(self.tenant_id, response)
        return response

    async def ask(self, request: PortfolioAskRequest) -> PortfolioAskResponse:
        """Answer a natural-language question grounded in portfolio-wide hybrid search
        plus cross-contract risk correlation.
        """
        start = time.monotonic()
        correlation_id = str(uuid.uuid4())

        # ── 1. Portfolio-wide hybrid retrieval ─────────────────────────
        document_ids = (
            [uuid.UUID(d) for d in request.document_ids] if request.document_ids else None
        )
        results, _metrics = await self._vector_search().hybrid_search(
            tenant_id=uuid.UUID(self.tenant_id),
            query=request.query,
            limit=request.max_citations,
            document_ids=document_ids,
        )
        name_by_upload_id = await self._resolve_contract_names([r.upload_id for r in results])

        # ── 2. Cross-contract risk correlation (optional, cached) ──────
        risk_items: list[RiskCorrelationItem] = []
        if request.include_risk_correlation:
            portfolio_summary = await self.summary()
            risk_items = portfolio_summary.top_findings

        # ── 3. Build grounded context + call LLM ───────────────────────
        context_blocks = []
        for r in results:
            label = name_by_upload_id.get(str(r.upload_id), str(r.upload_id))
            context_blocks.append(
                f"[{label}] ({r.clause_type or 'unclassified'}): {r.text}"
            )
        risk_block = "\n".join(f"- {f.kind}: {f.summary}" for f in risk_items) or "None detected."

        user_prompt = f"""Portfolio-wide retrieved evidence:

{chr(10).join(context_blocks) if context_blocks else "No matching clauses found."}

Cross-contract risk correlation detected:
{risk_block}

Question: {request.query}"""

        provider = llm_registry.get("openai")
        if not provider:
            provider = OpenAIProvider(api_key=settings.openai_api_key)
            llm_registry.register(provider)

        llm_request = LLMRequest(
            system_prompt=PORTFOLIO_AGENT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            model="gpt-4o",
            temperature=0.2,
            max_tokens=1200,
        )

        try:
            response: LLMResponse = await provider.generate(llm_request)
            answer_text = response.text
            model_used = response.model or llm_request.model
        except Exception as exc:  # pragma: no cover - fallback path
            logger.error("Portfolio intelligence LLM call failed: %s", exc)
            answer_text = (
                "The portfolio intelligence agent couldn't reach the LLM provider. "
                "Here is the raw retrieved evidence and detected risk correlation instead."
            )
            model_used = "fallback"

        citations = [
            Citation(
                chunk_id=str(r.chunk_id),
                upload_id=str(r.upload_id),
                contract_name=name_by_upload_id.get(str(r.upload_id)),
                clause_type=r.clause_type,
                snippet=r.text[:280],
                similarity_score=round(r.similarity_score, 4),
            )
            for r in results
        ]

        latency_ms = int((time.monotonic() - start) * 1000)

        return PortfolioAskResponse(
            query=request.query,
            answer=answer_text,
            citations=citations,
            risk_correlation=risk_items,
            model=model_used,
            correlation_id=correlation_id,
            latency_ms=latency_ms,
        )
