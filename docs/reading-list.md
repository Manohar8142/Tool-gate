# Reading list

Curated sources behind toolgate's thesis. Read in this order.

## 1. The problem: why agents get owned

- **Simon Willison — prompt injection series** — https://simonwillison.net/tags/prompt-injection/
  The canonical explanation of why prompt injection is unsolved and why
  "detect the injection" fails. His **"lethal trifecta"** post (private data +
  untrusted content + exfiltration channel) is toolgate's taint model in prose.
- **OWASP Top 10 for LLM Applications** — https://genai.owasp.org/
  LLM01 (prompt injection) and LLM06 (excessive agency) are the two toolgate
  addresses. Speak this vocabulary with security buyers.
- **OWASP Agentic Security Initiative** — https://genai.owasp.org/initiatives/#agenticinitiative
  Agent-specific threat taxonomy: memory poisoning, tool misuse, privilege compromise.
- **Lakera — Q4 2025 agent attacks review** — https://www.lakera.ai/blog/the-year-of-the-agent-what-recent-attacks-revealed-in-q4-2025-and-what-it-means-for-2026
  Real incidents, useful for pitch anecdotes.

## 2. The gap: why existing controls don't cover it

- **Why AI agent authorization is still unsolved (2026)** — https://dev.to/webpro255/why-ai-agent-authorization-is-still-unsolved-in-2026-5hdk
  The three-layer framing (authn / API authz / action authz) toolgate uses.
- **Aport — Agent AuthN/AuthZ: what works, what doesn't** — https://aport.io/blog/best-ai-agent-authentication-authorization-2026/
- **arXiv — "Before the Tool Call: Deterministic Pre-Action Authorization"** — https://arxiv.org/pdf/2603.20953
  Academic validation of the exact approach (deterministic, pre-action).
- **Gravitee — State of AI Agent Security 2026** — https://www.gravitee.io/blog/state-of-ai-agent-security-2026-report-when-adoption-outpaces-control
  Source of the adoption-vs-control stats used in the pitch.

## 3. Prior art: what to learn from, what not to rebuild

- **LlamaFirewall (Meta, open source)** — https://arxiv.org/html/2505.03574v1
  Inference-layer guardrails; complementary, not competing — it classifies
  content, toolgate authorizes actions.
- **Invariant Labs mcp-scan → Snyk Agent Scan** — https://appsecsanta.com/mcp-scan
  Static scanning is the solved/acquired part of the market. Note their
  "tool pinning" idea (hash tool descriptions to catch rug pulls) — a good
  future toolgate feature.
- **Open Policy Agent (OPA) as agent guardrail** — https://codilime.com/blog/why-use-open-policy-agent-for-your-ai-agents/
  The "policy engine as intelligent proxy" pattern; OPA/Rego is the
  enterprise-familiar comparison point ("toolgate = OPA for agent actions,
  with session context built in").
- **MCP gateway landscape** — https://www.lunar.dev/post/the-best-open-source-mcp-gateways-in-2026 and https://composio.dev/content/best-mcp-gateway-for-developers
  Know the gateways (Obot, Lunar MCPX, MintMCP, Docker) — they are
  distribution partners/embedders, not competitors.

## 4. Protocol and ecosystem fundamentals

- **MCP specification — security best practices** — https://modelcontextprotocol.io/specification
- **Claude Code hooks reference** — https://docs.claude.com/en/docs/claude-code/hooks
  The PreToolUse contract the adapter implements.
- **EU AI Act — high-risk obligations (enforcement from 2026-08-02)** — https://artificialintelligenceact.eu/
  The compliance catalyst: action-level logging and human oversight map
  directly to toolgate's audit log and `require_approval`.

## 5. Market context (for the pitch)

- **MarketsandMarkets — agentic AI security market** — https://www.marketsandmarkets.com/ResearchInsight/agentic-ai-security-companies.asp
  $1.65B (2026) → $13.52B (2032), 42% CAGR.
- **Check Point acquires Lakera (~$300M, 2025)** — category validation.
- **Snyk acquires Invariant Labs (2025)** — OSS security tooling for agents is
  an acquisition target; the open-core path has proven exits.
