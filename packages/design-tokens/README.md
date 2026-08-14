# @s2p-edge/design-tokens

Unified Light / Day / Dark CSS custom properties for S2PEdge products.

**Source of truth:** `theme.css` in this package.

**Deploy note:** ProcuraAI and Contract Risk Edge Docker frontend builds only copy their own `frontend/` trees, so each app currently vendors a copy:

- `ProcuraAI/frontend/src/styles/s2p-theme.css`
- `ContractRiskEdge/frontend/styles/s2p-theme.css`

When changing tokens, update this file **and** both vendored copies (or wire monorepo package imports into both Docker build contexts).
