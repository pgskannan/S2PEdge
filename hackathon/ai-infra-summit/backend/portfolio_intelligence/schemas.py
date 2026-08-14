"""Request/response schemas for the Portfolio Intelligence agent.

Mirrors the conventions used elsewhere in ContractRiskEdge's domain modules
(pydantic BaseModel, snake_case fields, explicit Optional typing).
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class PortfolioAskRequest(BaseModel):
    """A natural-language question spanning the tenant's whole contract portfolio."""

    query: str = Field(..., min_length=1, max_length=2000)
    document_ids: Optional[list[str]] = Field(
        default=None,
        description="Optional: restrict the query to a subset of contracts. "
        "Omit to search the full portfolio.",
    )
    max_citations: int = Field(default=8, ge=1, le=25)
    include_risk_correlation: bool = Field(
        default=True,
        description="Include duplicate obligations / conflicting clauses / renewal "
        "overlaps relevant to the answer.",
    )


class Citation(BaseModel):
    chunk_id: str
    upload_id: Optional[str] = None
    contract_name: Optional[str] = None
    clause_type: Optional[str] = None
    snippet: str
    similarity_score: float


class RiskCorrelationItem(BaseModel):
    kind: str  # "duplicate_obligation" | "conflicting_clause" | "renewal_overlap"
    severity: str
    summary: str
    contract_a: Optional[str] = None
    contract_b: Optional[str] = None


class PortfolioAskResponse(BaseModel):
    query: str
    answer: str
    citations: list[Citation]
    risk_correlation: list[RiskCorrelationItem] = Field(default_factory=list)
    model: str
    correlation_id: str
    latency_ms: int


class PortfolioSummaryResponse(BaseModel):
    """Lightweight summary endpoint — no LLM call, just the correlation detectors."""

    duplicate_obligations: int
    conflicting_clauses: int
    renewal_overlaps: int
    top_findings: list[RiskCorrelationItem]
