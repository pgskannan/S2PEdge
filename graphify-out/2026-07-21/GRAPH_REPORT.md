# Graph Report - S2PEdge  (2026-07-20)

## Corpus Check
- 44 files · ~11,574 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 269 nodes · 399 edges · 30 communities (27 shown, 3 thin omitted)
- Extraction: 79% EXTRACTED · 21% INFERRED · 0% AMBIGUOUS · INFERRED: 83 edges (avg confidence: 0.51)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9a4738bf`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- base.py
- EffectiveSupplierState
- Supplier
- DefaultSupplierValidationPolicy
- Physical Migration Plan: `public.*` → `core.*`
- package.json
- commodity_gl_mapping.py
- gl_mapping.py
- item.py
- supplier_master_data.py
- SupplierRepository
- Deployment Readiness Checklist
- design-tokens/package.json
- ADR: `core` vs `public` schema ownership
- Fund
- Geography
- InternalOrder
- ProfitCenter
- WBSElement
- audit/package.json
- core/package.json
- supplier.py
- supplier_performance_score.py
- supplier_price_history.py
- identity/package.json
- supplier/__init__.py
- README.md
- s2p-edge-core

## God Nodes (most connected - your core abstractions)
1. `Supplier` - 29 edges
2. `EffectiveSupplierState` - 20 edges
3. `SupplierStatus` - 17 edges
4. `EffectiveStateType` - 17 edges
5. `BlockType` - 16 edges
6. `BlockScope` - 16 edges
7. `SupplierBlock` - 15 edges
8. `MergeSource` - 11 edges
9. `SupplierValidationPolicy` - 10 edges
10. `DefaultSupplierValidationPolicy` - 10 edges

## Surprising Connections (you probably didn't know these)
- `Supplier` --uses--> `SupplierBlock`  [INFERRED]
  packages/core/python/s2p_edge_core/supplier/aggregate.py → packages/core/python/s2p_edge_core/supplier/blocks.py
- `Supplier` --uses--> `BlockScope`  [INFERRED]
  packages/core/python/s2p_edge_core/supplier/aggregate.py → packages/core/python/s2p_edge_core/supplier/enums.py
- `Supplier` --uses--> `BlockType`  [INFERRED]
  packages/core/python/s2p_edge_core/supplier/aggregate.py → packages/core/python/s2p_edge_core/supplier/enums.py
- `Supplier` --uses--> `MergeSource`  [INFERRED]
  packages/core/python/s2p_edge_core/supplier/aggregate.py → packages/core/python/s2p_edge_core/supplier/enums.py
- `Supplier` --uses--> `SupplierStatus`  [INFERRED]
  packages/core/python/s2p_edge_core/supplier/aggregate.py → packages/core/python/s2p_edge_core/supplier/enums.py

## Import Cycles
- None detected.

## Communities (30 total, 3 thin omitted)

### Community 0 - "base.py"
Cohesion: 0.07
Nodes (21): Address, Base, Address model for the core schema.  Migrated from ProcuraAI's public.addresses (, Currency, Base, GLAccount, Base, BusinessUnit (+13 more)

### Community 1 - "EffectiveSupplierState"
Cohesion: 0.20
Nodes (20): Active -> Blocked (or add another block while already Blocked).          ── Idem, SupplierActivated, SupplierBlocked, SupplierDeactivated, SupplierDeleted, SupplierMerged, SupplierRestored, SupplierUnblocked (+12 more)

### Community 2 - "Supplier"
Cohesion: 0.11
Nodes (9): UUID, Draft -> Active or Inactive -> Active., Blocked -> Active (if no more active blocks). Deactivates the specified block., Active/Blocked/Inactive -> Deleted., Deleted -> Active. Explicit/manual only, no auto-restore., Active/Blocked/Inactive -> Merged.          Validates the target is a valid supp, Entity-aware active check: status must be Active and entity must be active., No transition permitted while Blocked except unblock(). (+1 more)

### Community 3 - "DefaultSupplierValidationPolicy"
Cohesion: 0.20
Nodes (12): SupplierAction, SupplierErrorCodes, DefaultSupplierValidationPolicy, is_supplier_eligible_for_procurement(), Protocol, Supplier, UUID, Pure predicate: can this supplier have new PO/PR created against it?      Callsi (+4 more)

### Community 4 - "Physical Migration Plan: `public.*` → `core.*`"
Cohesion: 0.14
Nodes (13): 0. Environment context, 1. Critical finding — resolve this before anything else in this plan, 2. Full inventory, 3. Ownership decisions needed, 4. Dependency graph, 5. Proposed migration sequence, 6. Open questions (need answers before execution starts), Category A — Already physically in `core` (verified via real, applied-looking migrations) (+5 more)

### Community 5 - "package.json"
Cohesion: 0.22
Nodes (8): description, name, private, version, workspaces, apps/contract-risk-edge, apps/procura-ai/frontend, packages/*

### Community 6 - "commodity_gl_mapping.py"
Cohesion: 0.28
Nodes (8): CommodityGLAuditLog, CommodityGLMapping, CommodityGLMappingVersion, Base, Commodity to GL Account mapping models., Audit trail for GL mapping changes., Commodity code to GL account mapping with priority and company scope., Version history for GL mapping changes.

### Community 7 - "gl_mapping.py"
Cohesion: 0.28
Nodes (8): GLMapping, GLMappingAuditLog, GLMappingVersion, Base, GL account mapping models for commodity-to-GL account resolution., Audit trail for GL mapping changes., Commodity to GL account mapping with priority-based resolution., Version history for GL mappings (effective dating).

### Community 8 - "item.py"
Cohesion: 0.25
Nodes (6): Category, Item, Base, Item model — purchasable products and services. Each item belongs to a tenant an, Item — a purchasable product or service within a tenant., Category — hierarchical grouping for items / commodities.

### Community 9 - "supplier_master_data.py"
Cohesion: 0.39
Nodes (8): Base, ShipToLocation, SupplierBankAccount, SupplierCategory, SupplierContact, SupplierLocation, SupplierOrderingMethod, SupplierTaxInformation

### Community 10 - "SupplierRepository"
Cohesion: 0.25
Nodes (6): Protocol, Supplier, Retrieve supplier by ID.          Args:             supplier_id: Supplier ID str, Persist supplier state.          Args:             supplier: Supplier aggregate, Repository protocol for persisting and retrieving suppliers.      Pure interface, SupplierRepository

### Community 11 - "Deployment Readiness Checklist"
Cohesion: 0.25
Nodes (7): Category B (gl_accounts, currencies, unit_of_measure) — COMPLETE, Deployment Readiness Checklist, Environment inventory, How to fill in the unknowns, Non-request-path tenant-context audit — RESOLVED (2026-07-13), `procuraai` findings (2026-07-13), Questions this checklist should answer before any real deployment

### Community 12 - "design-tokens/package.json"
Cohesion: 0.25
Nodes (7): description, files, name, private, version, README.md, theme.css

### Community 13 - "ADR: `core` vs `public` schema ownership"
Cohesion: 0.29
Nodes (6): ADR: `core` vs `public` schema ownership, Alternatives considered, Decision, History, Rule for new entities, Why

### Community 14 - "Fund"
Cohesion: 0.33
Nodes (4): Fund, Base, Fund Dimension Model  Dimension table for funds in budget allocations., Fund dimension for budget allocations.

### Community 15 - "Geography"
Cohesion: 0.33
Nodes (4): Geography, Base, Geography Dimension Model  Dimension table for geographies in budget allocations, Geography dimension for budget allocations.

### Community 16 - "InternalOrder"
Cohesion: 0.33
Nodes (4): InternalOrder, Base, Internal Order Dimension Model  Dimension table for internal orders in budget al, Internal Order dimension for budget allocations.

### Community 17 - "ProfitCenter"
Cohesion: 0.33
Nodes (4): ProfitCenter, Base, Profit Center Dimension Model  Dimension table for profit centers in budget allo, Profit Center dimension for budget allocations.

### Community 18 - "WBSElement"
Cohesion: 0.33
Nodes (4): Base, WBS Element Dimension Model  Dimension table for WBS (Work Breakdown Structure), WBS Element dimension for budget allocations., WBSElement

### Community 19 - "audit/package.json"
Cohesion: 0.40
Nodes (4): description, name, private, version

### Community 20 - "core/package.json"
Cohesion: 0.40
Nodes (4): description, name, private, version

### Community 21 - "supplier.py"
Cohesion: 0.50
Nodes (4): Base, Ensure required lifecycle columns are populated for ORM inserts., _set_supplier_defaults(), Supplier

### Community 22 - "supplier_performance_score.py"
Cohesion: 0.40
Nodes (3): Base, Supplier performance scoring for enterprise procurement.  Stores periodic scores, SupplierPerformanceScore

### Community 23 - "supplier_price_history.py"
Cohesion: 0.40
Nodes (3): Base, Supplier price history for catalog items.  Tracks price, currency, and effective, SupplierPriceHistory

### Community 24 - "identity/package.json"
Cohesion: 0.40
Nodes (4): description, name, private, version

## Knowledge Gaps
- **49 isolated node(s):** `name`, `version`, `private`, `description`, `apps/procura-ai/frontend` (+44 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Supplier` connect `Supplier` to `EffectiveSupplierState`, `SupplierRepository`, `DefaultSupplierValidationPolicy`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Why does `SupplierRepository` connect `SupplierRepository` to `Supplier`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Why does `DefaultSupplierValidationPolicy` connect `DefaultSupplierValidationPolicy` to `EffectiveSupplierState`, `Supplier`?**
  _High betweenness centrality (0.015) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `Supplier` (e.g. with `SupplierBlock` and `BlockScope`) actually correct?**
  _`Supplier` has 10 INFERRED edges - model-reasoned connections that need verification._
- **Are the 11 inferred relationships involving `EffectiveSupplierState` (e.g. with `Supplier` and `SupplierActivated`) actually correct?**
  _`EffectiveSupplierState` has 11 INFERRED edges - model-reasoned connections that need verification._
- **Are the 13 inferred relationships involving `SupplierStatus` (e.g. with `Supplier` and `SupplierActivated`) actually correct?**
  _`SupplierStatus` has 13 INFERRED edges - model-reasoned connections that need verification._
- **Are the 13 inferred relationships involving `EffectiveStateType` (e.g. with `Supplier` and `SupplierActivated`) actually correct?**
  _`EffectiveStateType` has 13 INFERRED edges - model-reasoned connections that need verification._