# Deployment Readiness Checklist

**Status:** Schema reconciliation work is feature-complete as of 2026-07-13 (see
`Physical_Migration_Plan.md` and `ADR_core_vs_public_schema_ownership.md`). This
document is the next step — deployment prerequisites, not more schema work.

## Environment inventory

| Environment | Current Alembic revision | Pending migrations | RLS applied | Notes |
|---|---|---|---|---|
| `procuraai_test` (local, `.env` `DATABASE_URL`) | `20260713_harden_currencies_uom` (head) — confirmed applied | None | Users: FORCE ON; Roles: FORCE ON; Suppliers: FORCE ON — all confirmed | `search_path = "$user", public` confirmed — unqualified FKs (tenants.id, commodity_codes.id) resolve correctly. Clean. |
| `procuraai` (local, `alembic.ini` fallback `sqlalchemy.url`) | `1ee33d3b98d9` — confirmed via direct query, NOT dead config | 119+ migrations behind head | Users: FORCE ON; Roles: FORCE ON; Suppliers: **not enabled** (still in `public`, schema-move migrations never ran here) | Real database, 122 tables, all in `public`, zero in `core`. A real second environment, not abandoned config — see "procuraai findings" below before touching it. `alembic.ini`'s fallback URL was also pointing at the nonexistent `postgres` role (same bug as `.env`) — fixed this session regardless of whether `procuraai` gets migrated. |
| Staging | **Unknown — no evidence one exists** | — | — | No staging config found anywhere in the codebase during this session's searches. Confirm out-of-band whether one exists at all before assuming it does or doesn't. |
| Production | **Unknown — no evidence one exists** | — | — | Same as above. `Physical_Migration_Plan.md` §0 explicitly notes: no evidence of a staging or production database was found anywhere in the codebase. Every "Complete" status claim in this project should be read as applying, at most, to `procuraai_test` on a local machine. |

## `procuraai` findings (2026-07-13)

Discovered via direct query (not assumed): 122 base tables, all still in `public`,
zero in `core`. Every schema-reconciliation migration this project has done
(suppliers + 8 org tables + currencies + gl_accounts + addresses → `core`, SCD2
columns, `categories`/`tax_codes`/`items` creation, RLS on suppliers) has never run
here. RLS on `users`/`roles` predates the reconciliation work and is already active;
RLS on `suppliers` is not, since that table hasn't moved to `core` here yet.

**Decision needed before any migration runs against this database — not a code
question, an operational one:** is `procuraai` actively used by anything today
(a running app instance, a developer's regular workflow, CI), or is it legacy/
abandoned? That answer should come before scheduling the 119-migration catch-up,
not after. If it's answered "actively used," the catch-up needs its own maintenance
window, a full backup first, and awareness that the whole run executes as one
transaction (`env.py` has no `transaction_per_migration` override — every lock taken
across all 119 migrations and 122 tables is held until the final commit).

## How to fill in the unknowns

Run these against each environment you confirm exists:

```bash
# Current revision
alembic current

# Full history vs. what's applied (shows drift, if any)
alembic history --verbose

# RLS status — run directly against the database
psql <connection> -c "SELECT schemaname, tablename, policyname, permissive FROM pg_policies WHERE tablename IN ('users', 'roles', 'suppliers');"
psql <connection> -c "SELECT relname, relforcerowsecurity FROM pg_class WHERE relname IN ('users', 'roles', 'suppliers');"
```

## Questions this checklist should answer before any real deployment

1. Does staging or production actually exist? (Not found in codebase — needs a human with infra access to confirm.)
2. If they exist, what Alembic revision are they on? Is it behind `procuraai_test`, ahead of it, or on a diverged branch?
3. Has the RLS migration chain (`20260408_add_users_rls`, `20260712_add_suppliers_rls`) ever been applied anywhere other than `procuraai_test`? Forcing RLS on in an environment with seed/production data that predates tenant-context-setting code (like the gap just fixed in `seed_demo_users.py`) could break existing writes.
4. Is there any manual schema drift — a table altered outside Alembic's history — in any environment? (`alembic history` won't catch this; requires a live `information_schema` comparison against what Alembic thinks the schema should be.)
5. What's the rollout order once this is answered? (Likely: apply the 3 pending migrations to `procuraai_test` first as the lowest-risk environment, confirm via smoke test, then repeat for any environment confirmed to exist.)

## Non-request-path tenant-context audit — RESOLVED (2026-07-13)

Per the seed-script RLS bug fixed earlier this session, audited every place in the
codebase that opens a DB session outside the normal HTTP request lifecycle
(`SessionLocal()` called directly, not via the request-scoped `get_db` dependency),
cross-referenced against which of those touch `User`, `Role`, or `Supplier` (the 3
RLS-protected models) without calling `set_tenant_context()`. 7 scripts total across
both audit passes (2 seed scripts fixed earlier + 5 found in the follow-up pass) —
all 7 now patched and verified directly against the actual files (import present,
call placed after tenant resolution and before the first RLS-protected query/write,
all compile clean):

- `scripts/seed_demo_users.py`, `app/seed/seed_procurement_master_data.py` (first pass)
- `scripts/provision_demo_user_access.py`, `scripts/seed_demo_approval_policy.py`,
  `scripts/seed_iam_groups_users.py` (writes — would have failed loudly)
- `scripts/check_finance_user.py`, `scripts/verify_iam_seed_state.py` (reads —
  would have failed quietly, silently returning zero rows and misreporting
  "user not found")

**Second pass (2026-07-13):** audited the remaining `app/services/*`, `app/core/`,
`app/platform/`, and `scripts/*` files that call `SessionLocal()`/`sessionmaker()`
directly, cross-referenced against `User`/`Role`/`Supplier` access. 3 more real gaps
found and fixed:

- `app/services/notification_digest_job.py` — scheduled digest job iterates
  recipients across every tenant in one session; now calls `set_tenant_context`
  per-recipient before the `User` lookup (previously would have silently sent
  zero digests once RLS is enforced).
- `app/services/scheduled_pr_release.py` — cross-tenant scan eagerly joined
  `User`/`Role` before any tenant context existed; rewritten to resolve the
  requester per-PR after setting that PR's tenant context (previously every PR
  would have been skipped as "no requester").
- `app/platform/notifications/service.py` (`send_po_email_to_supplier`, invoked
  from `pr_transition_service.py`'s post-commit auto-PO flow with a fresh,
  standalone session) — now sets tenant context from the PO's `tenant_id`
  before looking up `Supplier`/`User` (previously emails would go out with
  generic "Supplier"/"Procurement" placeholder text instead of real names).

Not RLS-relevant (checked, no gap): `app/core/permissions.py` (SessionLocal calls
are in commented-out TODO code, not live), `app/services/iam_bootstrap.py` (touches
Permission/IamGroup, neither RLS-protected), `app/demo/router.py` and
`app/platform/approvals/approval_listener.py` (don't touch User/Role/Supplier
directly, or delegate to already-audited code paths), `scripts/seed_budget_dimensions_runner.py`
(no User/Role/Supplier access).

Not audited in depth: the 6 test files that call `SessionLocal()` directly — lower
risk since they run inside the test harness's own tenant-context fixtures, but
worth a look if any bypass those fixtures.

## Category B (gl_accounts, currencies, unit_of_measure) — COMPLETE

Test coverage exists (CRUD through real API routes, SCD2 column persistence,
core-schema paths exercised end to end) and all 15 tests pass. `UnitOfMeasure`
ORM/schema parity is confirmed: `effective_from`, `effective_to`, `is_current`,
and the `created_at` server_default are all aligned between the ORM model and
the physical `core.unit_of_measure` table. `procuraai_test` already has the
migration applied; the ORM update was code-only and required no additional
Alembic revision.
