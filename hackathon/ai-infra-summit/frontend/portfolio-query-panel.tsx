/**
 * Portfolio Query Panel — minimal demo UI for the Portfolio Intelligence agent.
 *
 * Standalone component, written against the stack ContractRiskEdge's README documents
 * (Next.js 14, TypeScript, Tailwind CSS). Not yet wired into an authenticated app route —
 * see INTEGRATION.md step 6. Drop into `app/(authenticated)/portfolio-intelligence/page.tsx`
 * following the same layout pattern as the existing `search` and `clause-intelligence` pages.
 */
"use client";

import { useState } from "react";

type Citation = {
  chunk_id: string;
  upload_id: string | null;
  contract_name: string | null;
  clause_type: string | null;
  snippet: string;
  similarity_score: number;
};

type RiskCorrelationItem = {
  kind: string;
  severity: string;
  summary: string;
  contract_a: string | null;
  contract_b: string | null;
};

type PortfolioAskResponse = {
  query: string;
  answer: string;
  citations: Citation[];
  risk_correlation: RiskCorrelationItem[];
  model: string;
  correlation_id: string;
  latency_ms: number;
};

export default function PortfolioQueryPanel() {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<PortfolioAskResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleAsk() {
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/v1/intelligence/portfolio/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, max_citations: 8, include_risk_correlation: true }),
      });
      if (!res.ok) throw new Error(`Request failed: ${res.status}`);
      setResult(await res.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-3xl mx-auto p-6 space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Portfolio Intelligence</h1>
        <p className="text-sm text-slate-500 mt-1">
          Ask a question across your entire contract portfolio — not just one document.
        </p>
      </div>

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
          disabled={loading}
        >
          {loading ? "Searching…" : "Ask"}
        </button>
      </div>

      {error && <div className="text-sm text-red-600">{error}</div>}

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
