# ADR: `core` vs `public` schema ownership

**Status:** Accepted (retroactively documented — the decision was already made and
implemented in code before this ADR was written; see "History" below).
**Date decided:** 2026-07-12 (commit `7f89517`, `s2p_edge_core` repo).
**Date documented:** 2026-07-13.

## Decision

- **`public` (ProcuraAI/backend's own local models) is the permanent, canonical owner
  of:** `tenants`, `roles`, `users`, `commodity_codes` (plus their existing companion
  tables — `CommodityCodeVersion`, `CommodityAuditLog` — and `users`' richer fields:
  `token_version`, `pr_defaults_json`, `last_notification_digest_at`, `user_code`).
- **`core` (the shared `s2p_edge_core` ORM package) owns shared procurement /
  master-data entities:** suppliers, GL/commodity mapping tables, the 8 org dimension
  tables (company_codes, cost_centers, profit_centers, internal_orders, wbs_elements,
  funds, business_units, geographies), currencies, gl_accounts, unit_of_measure,
  addresses, categories, tax_codes, and (once built) items.
- **New shared/reference entities added to `s2p_edge_core` going forward reference
  `tenants`/`users`/`roles`/`commodity_codes` via unqualified `ForeignKey("tenants.id")`
  style FKs (no `core.` prefix)** — this deliberately resolves via Postgres `search_path`
  to `public`, where these tables actually live. This is not a shortcut or an oversight;
  it's the mechanism that makes the ownership split work without every `core` table
  needing a cross-schema-qualified FK.

## Why

`s2p_edge_core` originally grew its own `Tenant`, `Role`, `User`, and `CommodityCode`
model classes, each declared with `schema="core"`. ProcuraAI/backend never adopted
them — it kept using its own local models for these four entities, which by the time
this was investigated already had materially more functionality (RLS on `users`,
`token_version` for session invalidation, companion version/audit tables for
`commodity_codes`). Meanwhile, `s2p_edge_core`'s duplicate classes were purely
FK-anchors: 20+ other `core` tables pointed at `core.tenants.id`, `core.users.id`,
`core.roles.id`, or `core.commodity_codes.id`, and no physical `core.tenants` (etc.)
table had ever actually been created by any migration — the duplicates only existed
as ORM declarations.

Because `s2p_edge_core`'s `Base` and ProcuraAI's own SQLAlchemy `Base` are the *same*
shared declarative registry (`app/db/base_class.py` re-exports
`s2p_edge_core.base.Base`), having two mapped classes both named `Tenant` (one in each
codebase) was a live bug, not just a style problem — the moment both were imported
together, `configure_mappers()` would raise (or silently misresolve relationship
string-lookups like `relationship("Tenant")`, depending on import order). This is
the same class of bug independently rediscovered and fixed for `Address` in this
session (see `Docs/Physical_Migration_Plan.md`) — evidently a recurring risk pattern
in this codebase whenever a "shared" model is added speculatively before checking
whether the other side already owns the concept.

## Alternatives considered

- **Move everything into `core`.** Rejected: would require migrating ProcuraAI's live
  `tenants`/`roles`/`users`/`commodity_codes` data and every RLS policy and consumer
  currently built against them, to absorb functionality (`token_version`, companion
  audit tables) that `core`'s versions never had. No compelling reason found to
  reopen this.
- **Split ownership entity-by-entity** (e.g. `commodity_codes` in `core`, the other
  three in `public`). Rejected: no domain reason found for treating `commodity_codes`
  differently from `tenants`/`roles`/`users` here, and a partial split creates a
  special case future contributors have to remember and re-derive.

## Rule for new entities

When adding a new model to `s2p_edge_core`, before declaring `schema="core"`:

1. Check whether ProcuraAI/backend already has a local model for the same concept
   (`grep -ril <ConceptName> ProcuraAI/backend/app/db/models/`). If yes, that's a
   signal this might be a Category-D-style duplicate, not a new shared entity — stop
   and check ownership before writing the model, not after.
2. If it's genuinely new/shared, declare it in `core` and reference `tenants`/`users`/
   `roles`/`commodity_codes` via **unqualified** FKs (`ForeignKey("tenants.id")`, not
   `ForeignKey("core.tenants.id")`) so it resolves correctly to `public` via
   `search_path`.
3. If two mapped classes for the same real-world concept ever exist simultaneously
   under the shared registry (even temporarily, mid-migration), that's a
   `configure_mappers()` risk, not just a naming collision to clean up later — verify
   it explicitly (`configure_mappers()` in a real venv, not just `alembic heads`)
   before considering a migration done.

## History

This decision was actually made and executed in commit `7f89517`
("fix(core): retire duplicate Tenant/Role/User/CommodityCode — resolves shared
registry collision breaking full app mapper configuration", 2026-07-12) — the same
commit that also authored `Docs/Physical_Migration_Plan.md`. That document's own
Category D section was never updated to reflect the fix landing in the same commit,
so it read as an open decision for a full day until this ADR and the corrective note
added to that document on 2026-07-13. Lesson folded into the rule above: verify
current repo state (git log, grep, actual file existence) before trusting a planning
document's account of what's still open, even one dated the same day.
