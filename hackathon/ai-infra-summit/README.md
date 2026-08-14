# Portfolio Risk Correlation & Grounded Q&A Agent

**Submission for the AI Infra Summit Hackathon (Sept 10-16, 2026, online build)**
Built on [ContractRiskEdge](https://github.com/contractriskedge/contractriskedge) — a
production-grade contract lifecycle management platform.

## What this is

A new orchestration layer that lets a user ask natural-language questions **across an
entire portfolio of contracts** (not just one document at a time) and get back a grounded,
cited answer plus a surfaced map of cross-contract risk correlation — duplicate obligations,
conflicting clauses, and vendor inconsistencies.

Example query: *"Which vendor contracts have indemnification terms weaker than our
standard, and are any of them renewing in the same window?"*

## Why it's genuinely new work

ContractRiskEdge already has strong infrastructure this agent builds on:

- **`backend/app/domains/vectors/services/vector_search_service.py`** — a production
  `VectorSearchService.hybrid_search()` that blends pgvector cosine similarity with
  PostgreSQL BM25 full-text search via Reciprocal Rank Fusion, tenant-isolated, already
  capable of searching across a tenant's whole document set.
- **`backend/app/domains/intelligence/cross_contract.py`** — a `CrossContractIntelligenceService`
  with duplicate-obligation detection, conflicting-clause detection, vendor inconsistency
  detection, and renewal-overlap analysis. **This service exists in the codebase but has
  no router and is not wired into the API anywhere** — it's dead code today.
- **`backend/app/domains/ai/orchestration/orchestrator.py`** — a governed LLM execution
  orchestrator with policy checks, guardrails, provider fallback chains, and cost tracking.

What's new in this hackathon build:

1. **Semantic upgrade**: `CrossContractIntelligenceService` currently detects similarity
   with a naive 5-gram Jaccard shingle comparison (`_text_similarity`). We replace/augment
   this with real embedding-based semantic similarity via `VectorSearchService`, so
   duplicate-obligation and conflicting-clause detection actually understands meaning, not
   just surface text overlap.
2. **A new orchestration agent** (`PortfolioIntelligenceAgent` in `service.py`) that takes a
   natural-language question, runs portfolio-wide hybrid search, feeds the results plus the
   cross-contract intelligence summary into the existing AI orchestration/guardrail
   pipeline, and returns a grounded, cited, cross-contract answer.
3. **A new router** (`intelligence/router.py` does not currently exist) exposing this over
   HTTP for the first time.
4. **A minimal frontend surface** to demo it.

## Architecture

```
User query
   │
   ▼
PortfolioIntelligenceAgent.ask()
   │
   ├─→ VectorSearchService.hybrid_search()      (portfolio-wide, tenant-isolated)
   ├─→ CrossContractIntelligenceService          (duplicate/conflict/renewal detection,
   │       .get_cross_contract_summary()          upgraded to use embeddings)
   │
   ▼
AIExecutionOrchestrator.execute()               (governed LLM call: policy check →
   │                                               guardrails → provider chain → cost track)
   ▼
Grounded, cited answer + risk correlation map
```

## Files in this submission

- `backend/portfolio_intelligence/schemas.py` — request/response models
- `backend/portfolio_intelligence/service.py` — `PortfolioIntelligenceAgent`
  (grounded Q&A, portfolio summary, TTL-cached), embedding-based similarity helper
- `backend/portfolio_intelligence/semantic_cross_contract.py` —
  `SemanticCrossContractIntelligenceService`, subclasses `CrossContractIntelligenceService`
  to swap in embedding-based similarity
- `backend/portfolio_intelligence/router.py` — new FastAPI endpoints
- `frontend/services/hooks/usePortfolioIntelligence.ts` — TanStack Query hooks matching
  `useSearch.ts`'s conventions
- `frontend/components/portfolio-intelligence/PortfolioIntelligenceHub.tsx` — demo UI
- `frontend/app-route/page.tsx` — route wrapper (see INTEGRATION.md for placement)
- `INTEGRATION.md` — exact steps to drop this into a running ContractRiskEdge instance,
  plus known gaps/pre-existing bugs found while integrating

## What's deliberately out of scope

This submission does **not** include ContractRiskEdge's core platform code (ingestion,
auth, workflow engine, e-signature, etc.) — that's an existing production system, not
hackathon output. This repo contains only the new agent/router/UI built during the
Sept 10-16 online-build window, plus enough documentation to show how it integrates.

## Judging rubric alignment

- **Application of Technology**: async multi-document hybrid vector+keyword search,
  governed LLM orchestration with guardrails and cost tracking, embedding-based
  cross-document risk correlation.
- **Presentation**: demo video walks through a real natural-language portfolio query and
  its grounded, cited answer.
- **Business Value**: portfolio-level risk correlation (concentration risk across vendors,
  inconsistent clause exposure) is a genuine enterprise legal-ops pain point that
  single-document review tools don't address.
- **Originality**: cross-contract correlation via semantic search + a previously-unwired
  intelligence service, rather than single-document analysis.
