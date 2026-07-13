# Physical Migration Plan: `public.*` → `core.*`

**Scope:** ProcuraAI/backend (Postgres) ↔ `s2p_edge_core` (shared ORM package)
**Status:** Planning only — no migrations in this plan have been written or run.
**Prepared:** 2026-07-12, based on direct inspection of both repos (not assumed from prior summaries).

> **2026-07-13 update — §1 and §2/Category B are now stale.** Three migrations landed in
> `ProcuraAI/backend/alembic/versions/` after this plan was written, chaining directly off
> the head this plan names below: `20260712_move_ref_tables` (moves `gl_accounts`,
> `currencies`, `unit_of_measure`, `payment_terms` from `public` to `core`),
> `20260712_add_currency_gl_scd2_columns` (adds the SCD2 columns to `core.currencies` and
> `core.gl_accounts`), and `20260712_pt_back_to_public` (moves `payment_terms` back to
> `public` — `core.PaymentTerms` was retired as a class, per commit `7f89517`, resolving
> the Category D-style question this plan left open for it). The true Alembic head is now
> `20260712_pt_back_to_public`, not `20260712_add_suppliers_rls` — confirmed via `alembic
> heads` in this session, not assumed. §1's live-database check and §6 open question 2 (as
> it relates to `payment_terms` specifically) are resolved. `commodity_codes`/`tenants`/
> `roles`/`users` (the rest of Category D) — see the correction below, this line was wrong.
>
> Separately, a new gap was found and fixed this session: `core.suppliers` and the 8
> `core` org tables (`company_codes`, `cost_centers`, `profit_centers`, `internal_orders`,
> `wbs_elements`, `funds`, `business_units`, `geographies`) were missing the same 3 SCD2
> columns — their ORM models already declared `effective_from`/`effective_to`/
> `is_current`, but the schema-move migrations never added them physically. Migration
> `20260713_add_org_supplier_scd2` adds them, backfilling `effective_from = created_at`
> for existing rows rather than stamping them with the migration run time. A second,
> corrective migration, `20260713_backfill_cur_gl`, backfills `effective_from = created_at`
> on `core.currencies`/`core.gl_accounts` too, since `20260712_add_currency_gl_scd2_columns`
> hadn't done that backfill (harmless in practice — both tables were empty).
>
> **2026-07-13, later same day — both migrations applied.** `alembic upgrade head` was run
> against `procuraai_test`; confirmed via `SELECT version_num FROM public.alembic_version`
> that it now reads `20260713_backfill_cur_gl`. All 11 tables (`suppliers` + 8 org tables +
> `currencies` + `gl_accounts`) physically have the 3 SCD2 columns, matching their ORM
> models. Alembic head is clean and single (`20260713_backfill_cur_gl`) — a duplicate-revision
> file left over from an in-place edit was found and removed. Deliberately still open, by
> decision: no partial unique index on `is_current` yet (tracked only as an in-code
> `TODO(scd2-versioning)` comment in `20260713_add_org_supplier_scd2_columns.py`, not a
> ticket) — add one before any code path writes a second row per business key.
>
> **2026-07-13, correcting this document's own Category D section (§2/§3/§5 step 2) —
> it was wrong from the moment this file was created.** Checked git log directly rather
> than trusting the prose: commit `7f89517` ("fix(core): retire duplicate
> Tenant/Role/User/CommodityCode — resolves shared registry collision breaking full app
> mapper configuration", 2026-07-12 11:43:24) is the *same commit that created this file*.
> That commit already deleted `s2p_edge_core.Tenant`, `.Role`, `.User`, and
> `.CommodityCode` outright, and rewrote every dependent FK in `s2p_edge_core` from
> `ForeignKey("core.tenants.id")` / `"core.users.id"` / `"core.commodity_codes.id"` to
> unqualified `ForeignKey("tenants.id")` / `"users.id"` / `"commodity_codes.id")` —
> resolving via Postgres `search_path` to ProcuraAI's existing `public.tenants` /
> `public.users` / `public.roles` / `public.commodity_codes`. No migration anywhere has
> ever created `core.tenants`/`core.roles`/`core.users`/`core.commodity_codes` physically
> (confirmed: zero matches across every file in `ProcuraAI/backend/alembic/versions/`), so
> there's nothing to clean up — this was never materialized, only ever an ORM-model
> duplicate, and it's gone.
>
> **So Category D is resolved, and has been since before this plan existed: `public` is
> the permanent owner of `tenants`, `roles`, `users`, and `commodity_codes`. `core` owns
> shared procurement/master-data entities.** This document's §2 Category D framing ("core.*
> is a temporary FK-anchor... needs an explicit decision"), §3's "Undecided" rows for these
> four entities, and §5 step 2 ("stop-and-ask") are all stale — the decision was already
> made and executed in code, just never reflected back into this doc's own prose.
>
> Practical consequence: `Item.commodity_code_id`'s unqualified `ForeignKey("commodity_codes.id")`
> (flagged earlier this session as a reason to hold off building `core.items`) is not
> ambiguous or blocked — it's correctly written, already consistent with this now-confirmed
> convention. `items` is unblocked.

---

## 0. Environment context

Two local Postgres databases are referenced in ProcuraAI/backend's config:

- `procuraai_test` — `DATABASE_URL` / `TEST_DATABASE_URL` in `.env` / `.env.example`. This is the database roadmap Task #7 refers to when it says "Complete (procuraai_test only)."
- `procuraai` — the fallback `sqlalchemy.url` hardcoded in `alembic.ini`, a separate local database.

**No evidence was found of a staging or production database anywhere in the codebase.** Every migration and every status claim ("Complete") should be read as applying, at most, to `procuraai_test` on someone's local machine, not a shared or production environment. This plan does not assume any migration has been applied anywhere beyond that.

Current Alembic head (verified via `alembic heads`, not assumed): **`20260712_add_suppliers_rls`** (the RLS pilot migration, file-only, not yet run against any database). Anything in this plan chains after that.

---

## 1. Critical finding — resolve this before anything else in this plan

Five tables have their ORM model in `s2p_edge_core` declaring `schema="core"` (i.e., the code expects to query `core.<table>`), but **no migration has ever physically moved them**. They still live in `public` schema in every environment that's ever run these migrations, including `procuraai_test`.

| Table | ORM class | Declared schema | Physically moved? |
|---|---|---|---|
| `gl_accounts` | `GLAccount` | `core` | **No** |
| `commodity_codes` | `CommodityCode` | `core` | **No** (also see §2 Category D — this table has a second, separate problem) |
| `unit_of_measure` | `UnitOfMeasure` | `core` | **No** |
| `currencies` | `Currency` | `core` | **No** |
| `payment_terms` | `PaymentTerms` | `core` | **No** |

This was confirmed by searching every Alembic migration in `ProcuraAI/backend/alembic/versions/` for any `SET SCHEMA` statement. Exactly two migrations do this — `20260711_schema_migration` (15 tables) and `20260711_org_schema_migration` (8 tables) — and none of the five tables above appear in either list.

**Why this matters:** `ProcuraAI/backend/app/db/models/__init__.py` already imports `Currency`, `UnitOfMeasure`, and `GLAccount` directly from `s2p_edge_core` (confirmed by direct inspection, not assumed). If the app is ever run against a database where these tables still sit in `public` — which, per the finding above, is every known database right now — any query against them will fail with "relation core.currencies does not exist" or equivalent.

**This has apparently not been caught yet.** A search of `ProcuraAI/backend/tests/` found zero test files that reference `GLAccount`, `s2p_edge_core.currency`, or `s2p_edge_core.unit_of_measure`. The test suite does not currently exercise these three tables through the core-schema path, which is the likely reason this gap hasn't surfaced as a failure.

**This needs a live-database check before the rest of this plan proceeds.** From this session I cannot connect to `procuraai_test` directly. Recommend running, against that database, before anything else:

```sql
SELECT table_schema, table_name FROM information_schema.tables
WHERE table_name IN ('gl_accounts','commodity_codes','unit_of_measure','currencies','payment_terms');
```

If they're in `public`, the app is currently broken for any code path that touches them (or those paths have simply never been exercised end-to-end). If they're somehow already in `core` despite no migration recorded doing it, something moved them outside Alembic's history and that needs its own investigation before trusting the migration record for anything else.

---

## 2. Full inventory

### Category A — Already physically in `core` (verified via real, applied-looking migrations)

23 tables, moved by `20260711_schema_migration` (15) and `20260711_org_schema_migration` (8):

**Supplier + GL/Commodity mapping family (15):** `suppliers`, `supplier_locations`, `supplier_company_data`, `supplier_contacts`, `supplier_bank_accounts`, `supplier_tax_information`, `supplier_categories`, `supplier_blocks`, `supplier_ordering_methods`, `gl_mappings`, `gl_mapping_versions`, `gl_mapping_audit_logs`, `commodity_gl_mappings`, `commodity_gl_mapping_versions`, `commodity_gl_audit_logs`

**Organization family (8):** `company_codes`, `cost_centers`, `profit_centers`, `internal_orders`, `wbs_elements`, `funds`, `business_units`, `geographies`

Ownership: `s2p_edge_core` is canonical. ProcuraAI already imports these classes directly (confirmed in `app/db/models/__init__.py`). No further action needed on these unless the live-database check in §1 turns up surprises.

### Category B — ORM says `core`, physical table still in `public` (the mismatch — highest priority)

`gl_accounts`, `commodity_codes`, `unit_of_measure`, `currencies`, `payment_terms` — see §1.

### Category C — Genuinely new to `core`, nothing to physically move

`items`, `categories` (added this session, no ProcuraAI equivalent found anywhere), `tax_codes` (added this session; confirmed no pre-existing tax reference table anywhere in ProcuraAI — the only live tax touchpoint is a free-entry `tax_rate_percent` field in `po_creation_service.py`, not a table).

These need to be **created fresh** in `core` schema whenever this package is first deployed against a real database — there is no `public.*` original to move.

### Category D — Confirmed duplicates: `core.*` is a temporary FK-anchor only, `public.*` remains the real source of truth

`tenants`, `roles`, `users`, `commodity_codes` (dual-listed — see Category B). Flagged with module-level warning comments in commit `fc085d8` this session. ProcuraAI does **not** import these `core.*` versions — it still uses its own `app/db/models/tenant.py`, `role.py`, `user.py`, `commodity_code.py`. These `core.*` copies exist only because 20+ other `core.*` tables have FKs pointing at `core.tenants.id` etc., and deleting them outright would break those FKs (verified this session — do not delete without first repointing every dependent FK).

`public.users` is materially richer than `core.users` (has `token_version`, `pr_defaults_json`, `last_notification_digest_at`, `user_code` — none of which exist on `core.users`) and is already RLS-protected (migration `20260408_add_users_rls`). `public.commodity_codes` has two companion tables (`CommodityCodeVersion`, `CommodityAuditLog`) that `core.commodity_codes` lacks entirely.

### Category E — Retired, no action needed

`audit_logs` — `core.audit_log` was deleted this session (commit `fc085d8`) once it was found to duplicate the live, already-integrated `public.audit_logs`. Decision is final; `public.audit_logs` is the sole source of truth going forward.

---

## 3. Ownership decisions needed

| Entity | Current physical location | Current canonical (per code) | Proposed final owner | Decision needed |
|---|---|---|---|---|
| Supplier + GL/Commodity mapping family (15 tables) | `core` | `s2p_edge_core` | `s2p_edge_core` (no change) | No — already resolved |
| Organization family (8 tables) | `core` | `s2p_edge_core` | `s2p_edge_core` (no change) | No — already resolved |
| `gl_accounts`, `unit_of_measure`, `currencies` | `public` | Ambiguous — ORM says core, table says public | `s2p_edge_core` / `core` | **Yes — physical move required** |
| `payment_terms` | `public` | `s2p_edge_core` (disclosed extraction, SCD2 done) | `s2p_edge_core` / `core` | **Yes — physical move required** |
| `commodity_codes` | `public` | `public` (ProcuraAI still uses its own) | Undecided | **Yes — does core.commodity_codes absorb CommodityCodeVersion/CommodityAuditLog, or does ProcuraAI's version become canonical and core.commodity_codes gets retired like audit_log was?** |
| `tenants`, `roles`, `users` | `public` | `public` (ProcuraAI still uses its own) | Undecided | **Yes — same question: does core absorb public's richer fields, or does public stay canonical and core.* gets retired?** |
| `items`, `categories`, `tax_codes` | Nowhere yet | `s2p_edge_core` | `s2p_edge_core` / `core` | No — uncontested, just needs creation |
| `addresses` | `public` | `s2p_edge_core` (disclosed extraction, SCD2 done) | `s2p_edge_core` / `core` | **Yes — physical move required, and live table's `valid_from`/`valid_to` columns need renaming to `effective_from`/`effective_to` as part of the same migration (already noted in the plan doc's Data Mapping tab, row 15)** |

The `commodity_codes`/`tenants`/`roles`/`users` question is the one this plan cannot resolve on its own — it needs an explicit decision (same pattern as the SCD2 freeze and the AuditLog retirement): does `core.*` become canonical and absorb the extra fields/companion tables from `public.*`, or does `public.*` stay canonical and the `core.*` copies get retired the way `audit_log` was? That decision changes the entire sequencing of Phase 3 below.

---

## 4. Dependency graph

**FK dependencies within `s2p_edge_core` itself** (verified via grep this session):
- `core.tenants.id` — 23+ dependent files (nearly every table)
- `core.users.id` — 4 dependents (`commodity_code.py`, `commodity_gl_mapping.py`, `gl_mapping.py`, plus its own)
- `core.roles.id` — 1 dependent (`user.py`)
- `core.commodity_codes.id` — 5 dependents (`commodity_gl_mapping.py`, `gl_mapping.py`, `item.py`, `supplier_master_data.py`, self-referencing `parent_id`)

Any move or retirement of `Tenant`/`Role`/`User`/`CommodityCode` has to account for these before touching anything — this is why they were marked as FK anchors rather than deleted this session.

**ProcuraAI code already importing from `s2p_edge_core`:** confirmed 60+ files across `app/api/`, `app/services/`, `app/repositories/`, `app/routers/`, `app/seed/`, `scripts/`, and `tests/` (full list obtainable via `grep -rl s2p_edge_core app` in that repo — not reproduced in full here for length, but it is not a short list and any table move needs to check whether it changes behavior for these consumers).

**Alembic chain:** linear, single head, `20260712_add_suppliers_rls`. No branch conflicts currently.

**Tests:** ProcuraAI has an extensive integration/unit suite (`tests/integration/`, `tests/unit/`) that already imports `s2p_edge_core` in `conftest.py` and checks for `"core.suppliers"` presence explicitly (line 74). This suite is the natural validation gate for Category A tables. It does **not** currently cover Category B tables (§1) — that gap should be closed before or during their migration, not after.

**Seed scripts (operational gap, not structural):** `app/seed/seed_procurement_master_data.py` and `scripts/seed_demo_users.py` query/insert `Supplier` directly without calling `set_tenant_context()` — found during the RLS pilot, not fixed. This is a prerequisite for actually applying the RLS policy (§ RLS status below), separate from the schema migration itself, but relevant to any step in this plan that assumes tenant context is always set.

---

## 5. Proposed migration sequence

This sequence assumes the Category D ownership question (§3) is resolved first — the steps below are written for the "public.* stays canonical, core.* absorbs it, ProcuraAI cuts over to core" direction, since that matches the pattern already used for Supplier/GL-mapping/Org (Category A). If the decision goes the other way for any entity, that entity's step gets replaced with "retire the core.* copy," matching how `audit_log` was handled.

1. **Resolve §1's live-database check first.** Confirm whether `gl_accounts`/`commodity_codes`/`unit_of_measure`/`currencies`/`payment_terms` are actually broken right now in `procuraai_test`, or whether there's a reconciliation this plan is missing. Nothing else should proceed until this is a known quantity, not an assumption.

2. **Resolve the Category D ownership decision** (commodity_codes/tenants/roles/users) — stop-and-ask, not something to sequence around.

3. **Physical move: `gl_accounts`, `unit_of_measure`, `currencies`** — lowest risk of the remaining moves (no companion tables, no duplicate-model complexity, already Category A-adjacent since their sibling tables in the same families are already moved). New Alembic migration, same `IF EXISTS` / `DROP ... CASCADE` guarded pattern as `20260711_schema_migration`. Add test coverage for these three before or alongside the move, closing the gap noted in §4.

4. **Physical move: `payment_terms`, `addresses`** — same pattern, plus the `valid_from`/`valid_to` → `effective_from`/`effective_to` column rename for `addresses` (already documented as required in the plan doc).

5. **`commodity_codes`/`tenants`/`roles`/`users`** — sequencing depends entirely on §3's decision. If `core.*` absorbs `public.*`: bring over the missing fields/companion tables first (e.g. `CommodityCodeVersion`, `CommodityAuditLog`, `token_version`, `pr_defaults_json`), then move the physical table, then repoint ProcuraAI's imports, then retire ProcuraAI's local model files. If `public.*` stays canonical: retire the four `core.*` copies the same way `audit_log` was retired, which requires first repointing the 23+4+1+5 dependent FKs listed in §4 to something else (or reconsidering whether they need to be FKs into `core` at all).

6. **Import cutover** — for every table moved, confirm which ProcuraAI files were importing the old `public`-schema local model (if any existed) vs. already importing from `s2p_edge_core`, and update the stragglers.

7. **Validation gate after every step:** row counts match pre/post move, `configure_mappers()` clean, the existing integration suite passes, and (per the Risk Register's standing rule from this session) any claim of "verified" is backed by pasted real command output, not a description.

8. **Rollback:** every migration in this plan should ship a real `downgrade()` — unlike the RLS migration (where downgrade was correctly left as a no-op for security reasons), schema moves are reversible and should use the same `ALTER TABLE core.<table> SET SCHEMA public` pattern already established in `20260711_schema_migration`'s own `downgrade()`.

---

## 6. Open questions (need answers before execution starts)

1. What does the live-database check in §1 actually show? (Cannot be answered from this session — needs someone with `procuraai_test` access.)
2. Category D: does `core.*` absorb `public.*`, or does `public.*` stay canonical? This is the single biggest unresolved decision and it changes the shape of Phase 5 entirely.
3. Is there a staging/production database this plan needs to account for, beyond the two local databases found in config? Nothing in the codebase suggests one exists, but that should be confirmed rather than assumed.
4. Should the seed-script `set_tenant_context()` gap (§4) be fixed as part of this migration project, or tracked separately as an RLS rollout prerequisite? (Recommended: separate — it's an RLS concern, not a schema-location concern, and conflating them risks scope creep in an already large project.)
