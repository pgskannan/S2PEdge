# Integration steps (dropping this into a running ContractRiskEdge instance)

This code was written and verified against the actual module structure and import paths
in ContractRiskEdge's `backend/app/domains/` tree (checked directly against
`vectors/services/vector_search_service.py`, `intelligence/cross_contract.py`,
`ai/copilot.py`, `clause_intel/router.py`, `services/hooks/useSearch.ts`, and
`services/api/client.ts` for exact class names, method signatures, and conventions). It
is not committed into the private ContractRiskEdge repo — copy it in during the build
window.

## 1. Copy the backend module

```
cp -r backend/portfolio_intelligence  <ContractRiskEdge>/backend/app/domains/portfolio_intelligence
```

## 2. Register the router

In `backend/app/main.py`, alongside the other `app.include_router(...)` calls:

```python
from app.domains.portfolio_intelligence.router import router as portfolio_intelligence_router
...
app.include_router(portfolio_intelligence_router, prefix="/api/v1")
```

This exposes:
- `GET  /api/v1/intelligence/portfolio/summary`
- `POST /api/v1/intelligence/portfolio/ask`

## 3. Copy the frontend files

```
cp frontend/services/hooks/usePortfolioIntelligence.ts   <ContractRiskEdge>/frontend/services/hooks/
cp frontend/components/portfolio-intelligence/PortfolioIntelligenceHub.tsx \
   <ContractRiskEdge>/frontend/components/portfolio-intelligence/PortfolioIntelligenceHub.tsx
mkdir -p "<ContractRiskEdge>/frontend/app/(authenticated)/portfolio-intelligence"
cp frontend/app-route/page.tsx \
   "<ContractRiskEdge>/frontend/app/(authenticated)/portfolio-intelligence/page.tsx"
```

(`app-route/` is named that way in this staging repo only to avoid an awkward literal
`(authenticated)` parenthesized directory here — see the comment at the top of
`app-route/page.tsx`.)

## 4. Verify dependencies resolve

`router.py` uses `get_db` / `get_tenant_id` from `app.dependencies` — the same DI pair
used by `clause_intel/router.py`. If your checkout's dependency module has since moved,
update the import in `router.py` accordingly.

## 5. LLM provider

`service.py` reuses the exact `OpenAIProvider` / `LLMRequest` / `llm_registry` pattern
from `ai/copilot.py::ReviewCopilotService.suggest()`. If `llm_registry` already has an
"openai" provider registered at startup (it should, if the copilot feature works), no
extra configuration is needed.

## 6. Demo data

For the live demo: batch-ingest a portfolio of 10-30 sample contracts/SOWs through the
existing ingestion pipeline (`POST /api/v1/ingest/upload`, or the batch endpoints in
`ingestion/batch_router.py`) before recording the walkthrough, so
`GET /intelligence/portfolio/summary` and `POST /intelligence/portfolio/ask` have real
cross-contract signal to surface.

## Status: closed gaps (as of this commit)

- Semantic similarity wired in. `semantic_cross_contract.py` subclasses
  `CrossContractIntelligenceService`, overriding `find_duplicate_obligations()` and
  `find_conflicting_clauses()` to score via `embedding_similarity()` instead of the
  parent's naive Jaccard-shingle comparison. `PortfolioIntelligenceAgent._cross_contract()`
  now instantiates the subclass.
- Caching added. `summary()` has a process-local TTL cache (5 min) so `POST /ask`
  doesn't re-run pairwise comparisons on every request. Noted as an MVP — should move to
  Redis (already in `docker-compose.yml`) before this runs multi-instance.
- Frontend route wired. `usePortfolioIntelligence.ts` (TanStack Query hooks using the
  shared `api` client, matching `useSearch.ts`'s conventions exactly) +
  `PortfolioIntelligenceHub.tsx` + a thin route wrapper.

## Known gaps still open

- Pre-existing bug found in `CrossContractIntelligenceService.find_conflicting_clauses()`
  (the original, not this submission's code): the SQL selects both `a.text` and `b.text`
  without column aliases, so `row.text` in Python can only resolve to one of them —
  `text_a` and `text_b` end up identical. `semantic_cross_contract.py` preserves this
  behavior deliberately (documented in its docstring) rather than silently changing the
  parent class's semantics. This needs a real decision and fix during build week — likely
  `SELECT a.text AS text_a, b.text AS text_b`. Worth fixing upstream in ContractRiskEdge
  regardless of the hackathon, since it means conflicting-clause detection has never
  actually compared two different chunks.
- No frontend design-system parity yet — `PortfolioIntelligenceHub.tsx` is deliberately
  simpler than `SearchHub.tsx` (no framer-motion, no `WidgetManager` integration, no
  left/right panel layout). Fine for a hackathon demo; would need real design-system
  work to ship as a permanent feature.
- No automated tests yet.
