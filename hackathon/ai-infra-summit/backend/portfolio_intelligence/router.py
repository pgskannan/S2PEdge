"""New API surface for the Portfolio Intelligence agent.

Follows the same DI conventions verified in backend/app/domains/clause_intel/router.py
(get_db / get_tenant_id from app.dependencies) so this drops in alongside the existing
domain routers without introducing a new pattern.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_tenant_id

from .schemas import PortfolioAskRequest, PortfolioAskResponse, PortfolioSummaryResponse
from .service import PortfolioIntelligenceAgent

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/intelligence/portfolio", tags=["Portfolio Intelligence"])


async def get_portfolio_agent(
    session: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id),
) -> PortfolioIntelligenceAgent:
    return PortfolioIntelligenceAgent(session=session, tenant_id=tenant_id)


@router.get("/summary", response_model=PortfolioSummaryResponse)
async def get_portfolio_summary(
    agent: PortfolioIntelligenceAgent = Depends(get_portfolio_agent),
) -> PortfolioSummaryResponse:
    """No-LLM-call summary: duplicate obligations, conflicting clauses, renewal overlaps."""
    return await agent.summary()


@router.post("/ask", response_model=PortfolioAskResponse)
async def ask_portfolio(
    body: PortfolioAskRequest,
    agent: PortfolioIntelligenceAgent = Depends(get_portfolio_agent),
) -> PortfolioAskResponse:
    """Natural-language, grounded, cited Q&A across the tenant's whole contract portfolio."""
    return await agent.ask(body)
