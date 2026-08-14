/**
 * Portfolio Intelligence hooks — grounded cross-contract Q&A + risk correlation.
 *
 * Mirrors the conventions verified in services/hooks/useSearch.ts: TanStack Query,
 * the shared `api` client (services/api/client.ts), and the same
 * queryKey / staleTime / gcTime shape used by useSearch/useSearchPulse.
 */

import { useQuery, useMutation } from "@tanstack/react-query";
import { api } from "@/services/api/client";

// ── Types (mirrors backend/portfolio_intelligence/schemas.py) ─────

export interface Citation {
  chunk_id: string;
  upload_id: string | null;
  contract_name: string | null;
  clause_type: string | null;
  snippet: string;
  similarity_score: number;
}

export interface RiskCorrelationItem {
  kind: string;
  severity: string;
  summary: string;
  contract_a: string | null;
  contract_b: string | null;
}

export interface PortfolioSummaryResponse {
  duplicate_obligations: number;
  conflicting_clauses: number;
  renewal_overlaps: number;
  top_findings: RiskCorrelationItem[];
}

export interface PortfolioAskRequest {
  query: string;
  document_ids?: string[];
  max_citations?: number;
  include_risk_correlation?: boolean;
}

export interface PortfolioAskResponse {
  query: string;
  answer: string;
  citations: Citation[];
  risk_correlation: RiskCorrelationItem[];
  model: string;
  correlation_id: string;
  latency_ms: number;
}

const portfolioIntelligenceKeys = {
  summary: () => ["portfolio-intelligence", "summary"] as const,
};

// ── Summary (no-LLM-call) ──────────────────────────────────────────

export function usePortfolioSummary() {
  return useQuery({
    queryKey: portfolioIntelligenceKeys.summary(),
    queryFn: () => api.get<PortfolioSummaryResponse>("/intelligence/portfolio/summary"),
    staleTime: 60_000,
    gcTime: 5 * 60_000,
    retry: 2,
  });
}

// ── Ask (grounded Q&A, LLM-backed) ─────────────────────────────────

export function useAskPortfolio() {
  return useMutation({
    mutationFn: (body: PortfolioAskRequest) =>
      api.post<PortfolioAskResponse>("/intelligence/portfolio/ask", {
        max_citations: 8,
        include_risk_correlation: true,
        ...body,
      }),
  });
}
