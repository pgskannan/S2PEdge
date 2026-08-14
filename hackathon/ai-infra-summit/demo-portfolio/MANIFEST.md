# Demo Portfolio — 12 synthetic contracts

Entirely fictional (no real companies, no real contract text) — safe to include in the
public repo. All 12 documents are the same fictional customer, "Northwind Procurement
Holdings, Inc.," contracting with 10 fictional vendors, deliberately engineered to produce
the three signal types `PortfolioIntelligenceAgent` detects. Batch-ingest all 12 via the
existing ingestion pipeline before recording the demo.

## Engineered signal 1: Duplicate obligation (paraphrase, different vendors)

- `01_meridian-cloud-msa.txt` — "Provider shall maintain 99.9% monthly uptime... with
  service credits calculated as 5% of that month's fees for each full percentage point
  of shortfall..."
- `02_zenith-datacenter-colo.txt` — "Provider guarantees a monthly service availability
  of 99.9%... pro-rated service credit against the fees payable for that month, in an
  amount proportionate to the shortfall..."

Same obligation, different wording, different vendors — a literal-text match (the old
Jaccard-shingle approach) is weak here; embedding similarity should catch it cleanly.
**Suggested demo query**: "Do we have duplicate SLA obligations across different
vendors?"

## Engineered signal 2: Conflicting clauses (same vendor, different contracts)

- `05_brightpath-staffing-msa-2024.txt` vs `06_brightpath-staffing-sow-2026.txt` —
  liability cap jumps from $250,000 to $1,000,000, and indemnification scope expands
  from "gross negligence only" to "ordinary negligence included," for the same vendor.
- `07_coreline-software-license-eng.txt` vs `08_coreline-software-license-sales.txt` —
  Net 30 vs Net 60 payment terms, and capped vs. uncapped data-breach indemnification,
  negotiated independently by two departments with the same vendor.

**Suggested demo query**: "Which vendors have inconsistent liability or indemnification
terms across our contracts with them?"

## Engineered signal 3: Renewal overlap cluster

- `01_meridian-cloud-msa.txt` renews **Feb 15, 2027**
- `02_zenith-datacenter-colo.txt` renews **Feb 20, 2027**
- `03_vantage-analytics-msa.txt` renews **Feb 28, 2027**
- `04_northgate-logistics-sow.txt` renews **Mar 5, 2027**

All four fall within a ~19-day window — a renewal concentration risk (four vendor
relationships up for renegotiation nearly simultaneously).

**Suggested demo query**: "Do we have multiple vendor contracts renewing around the same
time?"

## Unengineered "noise" contracts (no deliberate cross-links)

`09_solace-security-consulting-msa.txt`, `10_crestline-marketing-agreement.txt`,
`11_everwell-benefits-admin-agreement.txt`, `12_atlas-freight-warehousing-msa.txt` — real
contract breadth (security, marketing, HR/benefits, freight) so hybrid search and the
grounded Q&A agent have a realistic, non-trivial corpus to retrieve from, not just the
engineered pairs. These also make good negative-control queries — e.g. asking about
Crestline's indemnification terms should return a single, un-conflicted answer.
