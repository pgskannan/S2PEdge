/**
 * PortfolioIntelligenceHub — cross-contract grounded Q&A + risk correlation.
 *
 * New for the AI Infra Summit Hackathon. Named/structured to match the existing
 * `<Feature>Hub.tsx` convention (see components/dashboard/search/SearchHub.tsx),
 * uses the shared `api` client + TanStack Query hooks rather than raw fetch().
 *
 * Deliberately simpler than SearchHub for now (no framer-motion, no WidgetManager
 * integration, no left/right panel layout) — see INTEGRATION.md for what's left to
 * bring this to full design-system parity.
 */

"use client";

import { useState } from "react";
import { AlertTriangle } from "lucide-react";
import {
  usePortfolioSummary,
  useAskPortfolio,
  type PortfolioAskResponse,
} from "@/services/hooks/usePortfolioIntelligence";

export function PortfolioIntelligenceHub() {
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<PortfolioAskResponse | null>(null);

  const { data: summary, isLoading: summaryLoading } = usePortfolioSummary();
  const askMutation = useAskPortfolio();

  async function handleAsk() {
    if (!query.trim()) return;
    const response = await askMutation.mutateAsync({ query });
    setResult(response);
  }

  return (
    <div className="max-w-3xl mx-auto p-6 space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Portfolio Intelligence</h1>
        <p className="text-sm text-slate-500 mt-1">
          Ask a question across your entire contract portfolio — not just one document.
        </p>
      </div>

      {!summaryLoading && summary && (
        <div className="grid grid-cols-3 gap-3">
          <SummaryTile label="Duplicate obligations" value={summary.duplicate_obligations} />
          <SummaryTile label="Conflicting clauses" value={summary.conflicting_clauses} />
          <SummaryTile label="Renewal overlaps" value={summary.renewal_overlaps} />
        </div>
      )}

      <div className="flex gap-2">
        <input
          className="flex-1 border border-slate-300 rounded-md px-3 py-2 text-sm"
          placeholder="e.g. Which vendor contracts have weaker indemnification terms than our standard?"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleAsk()}
        />
        <button
          className="bg-slate-900 text-white text-sm rounded-md px-4 py-2 disabled:opacity-50"
          onClick={handleAsk}
          disabled={askMutation.isPending}
        >
          {askMutation.isPending ? "Searching…" : "Ask"}
        </button>
      </div>

      {askMutation.isError && (
        <div className="flex items-center gap-2 text-sm text-red-600">
          <AlertTriangle className="w-4 h-4" />
          {askMutation.error instanceof Error ? askMutation.error.message : "Something went wrong"}
        </div>
      )}

      {result && (
        <div className="space-y-4">
          <div className="bg-slate-50 border border-slate-200 rounded-md p-4">
            <p className="text-sm text-slate-800 whitespace-pre-wrap">{result.answer}</p>
            <p className="text-xs text-slate-400 mt-2">
              {result.model} · {result.latency_ms}ms
            </p>
          </div>

          {result.risk_correlation.length > 0 && (
            <div>
              <h2 className="text-sm font-medium text-slate-700 mb-2">
                Cross-contract risk correlation
              </h2>
              <ul className="space-y-1">
                {result.risk_correlation.map((item, i) => (
                  <li key={i} className="text-sm text-slate-600 flex gap-2">
                    <span className="uppercase text-[10px] font-semibold text-amber-700 bg-amber-50 px-1.5 py-0.5 rounded h-fit">
                      {item.severity}
                    </span>
                    <span>{item.summary}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {result.citations.length > 0 && (
            <div>
              <h2 className="text-sm font-medium text-slate-700 mb-2">Citations</h2>
              <ul className="space-y-2">
                {result.citations.map((c) => (
                  <li key={c.chunk_id} className="text-sm border border-slate-200 rounded-md p-3">
                    <div className="text-xs text-slate-500 mb-1">
                      {c.contract_name || c.upload_id} · {c.clause_type || "unclassified"} ·{" "}
                      {(c.similarity_score * 100).toFixed(0)}% match
                    </div>
                    <div className="text-slate-700">{c.snippet}</div>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function SummaryTile({ label, value }: { label: string; value: number }) {
  return (
    <div className="border border-slate-200 rounded-md p-3">
      <div className="text-2xl font-semibold text-slate-900">{value}</div>
      <div className="text-xs text-slate-500 mt-1">{label}</div>
    </div>
  );
}
