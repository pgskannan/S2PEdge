/**
 * Portfolio Intelligence route — cross-contract grounded Q&A.
 *
 * Drop this file at app/(authenticated)/portfolio-intelligence/page.tsx in the
 * ContractRiskEdge frontend (the "app-route" folder name here is just to avoid
 * committing a literal parenthesized path awkwardly in this staging repo — see
 * INTEGRATION.md). Matches the thin-wrapper pattern used by
 * app/(authenticated)/search/page.tsx.
 */

"use client";

import React from "react";
import { PortfolioIntelligenceHub } from "@/components/portfolio-intelligence/PortfolioIntelligenceHub";

export default function PortfolioIntelligenceRoute() {
  return <PortfolioIntelligenceHub />;
}
