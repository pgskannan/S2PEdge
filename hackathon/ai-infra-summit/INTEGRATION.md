# Integration steps (dropping this into a running ContractRiskEdge instance)

This code was written and verified against the actual module structure and import paths
in ContractRiskEdge's `backend/app/domains/` tree (checked directly against
`vectors/services/vector_search_service.py`, `intelligence/cross_contract.py`,
`ai/copilot.py`, and `clause_intel/router.py` for exact class names, method signatures,
and DI conventions). It is not committed into the private ContractRiskEdge repo — copy
it in during the build window.

## 1. Copy the module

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

## 3. Verify dependencies resolve

`router.py` uses `get_db` / `get_tenant_id` from `app.dependencies` — the same DI pair
used by `clause_intel/router.py`. If your checkout's dependency module has since moved,
update the import in `router.py` accordingly; nothing else in this module depends on
router-level wiring.

## 4. LLM provider

`service.py` reuses the exact `OpenAIProvider` / `LLMRequest` / `llm_registry` pattern
from `ai/copilot.py::ReviewCopilotService.suggest()`. If `llm_registry` already has an
"openai" provider registered at startup (it should, if the copilot feature works), no
extra configuration is needed.

## 5. Demo data

For the live demo: batch-ingest a portfolio of 10-30 sample contracts/SOWs through the
existing ingestion pipeline (`POST /api/v1/ingest/upload`, or the batch endpoints in
`ingestion/batch_router.py`) before recording the walkthrough, so
`GET /intelligence/portfolio/summary` and `POST /intelligence/portfolio/ask` have real
cross-contract signal to surface.

## 6. Known gaps to close during the build week

- `embedding_similarity()` in `service.py` is written as a drop-in replacement for
  `CrossContractIntelligenceService._text_similarity()` but is not yet wired into that
  class's `find_duplicate_obligations()` / `find_conflicting_clauses()` methods — those
  still call the original Jaccard-shingle method internally. Wiring the swap in is the
  first build-week task (either subclass `CrossContractIntelligenceService` and override
  `_text_similarity`, or patch it directly — subclassing is safer given it's shared
  production code).
- No caching on `summary()` yet — for a portfolio of any real size, the underlying
  `CrossContractIntelligenceService` queries do pairwise comparisons and will need either
  a result cache or a pre-computed nightly job before this is demo-safe at scale.
- No frontend route registered yet — `frontend/portfolio-query-panel.tsx` is a
  standalone component; it needs a page under `app/(authenticated)/` (see the
  `search` and `clause-intelligence` pages for the existing pattern) to actually render.
