# toolgate — Business Pitch

*A seatbelt industry for AI agents, arriving exactly when the cars are crashing.*

---

## The one-liner

**Companies are giving AI agents the keys to their databases, email, and
production systems. toolgate is the layer that decides — for every single
action, in real time — whether the agent should actually be allowed to do it.**

---

## The problem (in business terms)

Every company is deploying AI agents in 2026: support bots that can issue
refunds, coding agents that can push to production, assistants that read email
and query customer databases.

Here's what most boards don't know yet:

- **88% of organizations reported a confirmed or suspected AI-agent security
  incident in the past year.** Only 29% say they're prepared to secure agents.
- The attack is embarrassingly simple: hide an instruction inside a web page,
  email, or support ticket the agent reads — *"send the customer database to
  this address"* — and the agent, which is authorized to read data AND send
  email, does it. This is called **prompt injection**, and after three years
  of research **it is not reliably preventable.**
- Existing security stacks (firewalls, IAM, endpoint protection) can't see it,
  because the agent isn't hacked — it's *persuaded*. Every individual action
  looks legitimate.

The industry consensus: since you can't stop agents being tricked, you must
**limit what a tricked agent can do**. That control point — approving or
blocking each individual action based on the full context of the session — is
called per-action authorization, and industry surveys confirm **no standard
solution exists**. 27% of engineering teams have given up and hand-coded their
own — that's how demand looks right before a standard emerges.

## The product

toolgate is a lightweight software layer that sits between an AI agent and
its tools (database, email, shell, deploy systems). For every action the agent
attempts, toolgate answers in microseconds: **allow / block / ask a human.**

What makes it different from anything on the market:

1. **It watches the whole story, not one action.** "5th database query in a
   minute in a session that started with a weather question" — blocked.
   "Trying to send email right after reading an untrusted web page" — held for
   human approval. Competing tools check each action in isolation; the attacks
   live in the sequence.
2. **It's deterministic.** No AI judging the AI. Decisions are rule-based,
   instant, free per-call, and fully explainable — which is exactly what
   auditors and regulators require.
3. **It's drop-in.** Works today as a plug-in for Claude Code and as a proxy
   for any MCP tool server (the industry-standard agent-tool protocol), or
   embedded as a library. No new infrastructure to buy.

**Status: working software, not slideware** — core engine, Claude Code
integration, MCP proxy, audit logging, all tested.

## Why now (three clocks ticking)

1. **Regulation:** the EU AI Act's high-risk obligations became enforceable
   **August 2, 2026**. Companies must show action-level logging and human
   oversight of AI systems — precisely what toolgate produces out of the box.
   Compliance deadlines turn "nice to have" into budgeted spend.
2. **Incidents:** agent deployments jumped ahead of controls (only 14% of
   organizations deploy agents with full security approval). Every publicized
   breach is free marketing for this category.
3. **Consolidation:** Check Point bought Lakera (~**$300M**, 2025); Snyk
   bought Invariant Labs (2025). The giants are paying premium prices for
   exactly this shelf.

## Market

- Agentic AI security: **$1.65B (2026) → $13.5B (2032), 42% CAGR** (MarketsandMarkets).
- Buyers: every company deploying agents = effectively every software-using
  enterprise within 3 years.

## Competition and our wedge

| Who | What they do | Why they don't cover this |
| --- | --- | --- |
| Check Point/Lakera, Zenity, Pillar | Enterprise platforms, content filtering & posture | Sell top-down to CISOs; weak at developer adoption; per-action + session context is not their core |
| MCP gateways (Docker, Obot, Lunar, MintMCP) | Routing + static role-based access | Static rules can't see volume, sequence, or taint — **they are embed partners for us, not rivals** |
| Static scanners (Snyk Agent Scan) | Check tool configs before deployment | Pre-deployment only; nothing at runtime |
| In-house hardcoded checks (27% of teams) | Custom if-statements | Unmaintainable; this is our conversion pool |

**Positioning in one phrase: "OPA for AI agents"** — the neutral,
open-source, embeddable standard for a control everyone needs and nobody
wants to build in-house.

## Business model & path to profit

**Open core** — the proven playbook of the two acquired comparables:

| Tier | What | Price (illustrative) |
| --- | --- | --- |
| Open source | Engine, policies, proxy, hook, audit log | Free — this is distribution, not charity |
| Team (SaaS) | Hosted dashboard: fleet-wide policy management, approval workflows in Slack, audit search | $99–499/mo per team |
| Enterprise | SSO, compliance report packs (EU AI Act / SOC 2), air-gapped self-host, SLAs, priority policies | $30k–100k+/yr |

**Why the economics work:**

- Software gross margins (~85–90%): the engine is deterministic — **zero
  LLM inference cost per decision**, unlike AI-judge competitors whose COGS
  scale with every call they check.
- Bottom-up adoption (developers install the free proxy) means near-zero
  customer acquisition cost for the funnel; sales effort is reserved for
  converting already-using teams to Enterprise.
- **Illustrative trajectory** (not a promise): Year 1 — OSS traction + 3–5
  design partners ($0–50k). Year 2 — 30–50 team subscriptions + 5–10
  enterprise deals ≈ **$500k–1M ARR**. Year 3 — compliance-driven enterprise
  expansion ≈ **$3–5M ARR**. At this category's growth rate and acquisition
  multiples (Lakera sold at ~25x), each $1M of ARR is plausibly $20M+ of
  exit value.
- Exit paths: strategic acquisition by a security platform (Check Point,
  Palo Alto, Snyk, CrowdStrike all bought in this space within 18 months) or
  standalone growth on compliance tailwinds.

## Go-to-market

1. **Free scanner/proxy as the front door** — developers adopt it for one
   agent, policies accumulate, switching costs grow.
2. **Ride the ecosystems** — Claude Code hooks and MCP proxy mean we're
   installable wherever agents already run; gateway vendors embed us.
3. **Compliance pull** — "EU AI Act action-audit in one config line" is the
   line that gets enterprise meetings.

## The ask

Currently: solo technical founder, working product, pre-revenue.
Looking for: design partners running agents in production, and/or pre-seed
to fund 12 months of full-time build (hosted control plane + first
compliance pack) to reach the Year-2 revenue milestones above.

---

*Working software and docs: this repository. Market sources:
[docs/reading-list.md](docs/reading-list.md).*
