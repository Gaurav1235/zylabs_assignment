# Product Improvements

## 1. Five Weaknesses in the Current Design

1. **No authentication or access control.** Any user can read or modify any session. This makes the product unusable in a real team context — all sessions are shared globally, reports from competitive accounts can leak, and there is no concept of "my sessions" vs. a colleague's.

2. **Single LLM pass produces variable research quality.** For well-known companies, the briefing is thorough. For lesser-known companies or niche markets, Tavily results are thin and the analysis ends up generic. The quality check loop helps but can't invent information that doesn't exist on the web.

3. **No re-research after report is generated.** Once the workflow completes, the user can only chat with the existing report. They cannot trigger a new pass with a different framing, add a specific URL to scrape, or ask the system to dig deeper into a specific angle.

4. **No export or downstream delivery.** The report lives only in the browser. There's no PDF export, no email delivery, no Slack notification, and no CRM sync. A seller's primary workflow is in their email and CRM — if the report doesn't reach those surfaces, adoption will plateau.

5. **No collaboration.** A manager can't review a briefing before a meeting, an SDR can't hand off a researched account to an AE, and teams can't build a shared library of researched accounts that compounds over time.

---

## 2. Top 3 Improvements to Build Next

**Priority 1 — Authentication + team workspaces**
Without auth, this is a prototype. With auth, it becomes a team product with pricing leverage. Every other improvement (collaboration, CRM sync, analytics) depends on knowing who the user is. Build JWT auth, user accounts, and workspace-level session sharing. *(2 weeks)*

**Priority 2 — CRM integration (Salesforce / HubSpot)**
The highest-friction moment in the current flow is the gap between the Copilot and where sellers actually work. Syncing company data from CRM before research (so the seller doesn't have to type the company name) and pushing the completed report as a CRM activity after removes the copy-paste friction that kills tool adoption. *(3 weeks)*

**Priority 3 — PDF export + email delivery**
Sellers share briefings with colleagues and reference them during calls when they can't have a browser open. A one-click "Export PDF" and optional email delivery to yourself before the meeting is the lowest-cost, highest-adoption feature that exists — no new infrastructure, just a PDF renderer. *(3 days)*

---

## 3. Who Buys It, Who Uses It, and Why They Pay

**Buyer:** VP of Sales, Sales Operations, or RevOps at a B2B software company (50-1000 employees, deal sizes $20k–$500k ACV). They buy tools that move the revenue needle or reduce rep ramp time. They pay $30–$100/seat/month for category-leading tools.

**User:** Account Executives and SDRs. They are time-pressured and enter meetings underprepared because research is manual and unglamorous. They will use anything that saves them 45 minutes and makes them look sharper in front of a prospect.

**Why they pay:** The ROI pitch is simple. If one better-prepared discovery call converts at $100k ACV, the Copilot paid for itself for a team of 20 for a year. At $60/seat/month, a 20-person team is $1,200/month. One extra closed deal per quarter justifies the spend 80x over. The business argument is "first-call effectiveness" and "ramp time reduction for new AEs."

---

## 4. Success Metrics

**Adoption:** Sessions created per seller per week (target: ≥3/week/active user), Weekly Active Users.

**Quality:** Post-session user rating ("Was this report useful?" 1–5); percentage of sessions where the user also used the follow-up chat (signals the report created curiosity, not just checkbox completion).

**Business impact:** Meeting booked rate for researched accounts vs. unresearched (tracked via CRM integration); pipeline influenced by Copilot-researched accounts; average ramp time for new AEs (60-day comparison).

**Technical:** Workflow completion rate (>95% target); p95 workflow duration (<3 minutes); SSE reconnection rate (measures reliability).

---

## 5. 4-Week AI Roadmap

| Week | Focus |
|------|-------|
| 1 | **Research quality** — structured multi-angle Tavily queries (news, funding, leadership, product), LinkedIn company page scraping, smarter content extraction (relevance-weighted rather than character-truncated) |
| 2 | **Competitor analysis node** — a new LangGraph node that identifies top 3 competitors, compares positioning, and generates "why us vs. them" talking points specific to the prospect |
| 3 | **Personalized call brief generation** — given the report and the AE's name and role, generate a 1-page "Meeting Brief" (objective → key findings → recommended talk track → top 3 questions) formatted for quick pre-call reference |
| 4 | **Post-meeting debrief loop** — upload a call transcript, AI compares what was expected (from the report) vs. what the prospect revealed, surfaces new intelligence, and suggests next steps |

---

## 6. Biggest Cost, Scaling, and Reliability Risks

**Cost:** LLM API costs are the main variable. A single research run with one quality check retry costs approximately $0.08–0.25 in Claude Sonnet API calls + $0.01–0.05 in Tavily searches. At 500 runs/day across a team, that's $45–$150/day in third-party API costs. This scales linearly with usage and must be managed with per-user run limits and caching (cache identical company+objective combinations).

**Scaling:** SQLite is a single-writer database. At 20+ concurrent users, contention on writes will surface. At multiple uvicorn workers, in-memory SSE pub/sub breaks. The path forward is Postgres + Redis (documented in engineering-decisions.md), but represents 1–2 weeks of infrastructure work.

**Reliability:** The workflow depends on three external services — the LLM API, Tavily, and the company's website. All three can fail or rate-limit. Current failure handling degrades gracefully (partial reports rather than errors), but there is no retry policy with backoff on transient LLM API errors, no Tavily fallback search provider, and no circuit breaker.

---

## 7. Feature to Remove

**Remove the automatic quality check retry loop.** It adds 30–90 seconds of latency per iteration and the incremental quality improvement is often marginal — the second research pass commonly returns the same sources as the first with slightly different phrasing. Users told us (in user research contexts) they want *fast* results they can refine, not a slow system trying to be perfect.

Replace it with: a transparency mechanism that surfaces quality signals (source count, coverage gaps, confidence per section) in the report UI, and a manual "Research more on [topic]" button that lets the user direct follow-up research. This gives the user control, reduces latency by up to 2 minutes, and makes the system feel snappier.

---

## 8. Feature to Add

**Competitor Comparison Module.** When a seller walks into a meeting, they need to know not just about the prospect but how to position their own product against what the prospect is already evaluating. A "Competitor Landscape" section, generated by a dedicated analysis node, would: (1) identify which competing vendors the prospect is likely considering, (2) surface known strengths/weaknesses of those competitors, and (3) generate specific "why us over them" talking points tailored to this prospect's apparent priorities.

This feature requires minimal new infrastructure (one new LangGraph node, new prompts), delivers high seller value, and is defensible IP — generic AI tools won't do this as well as a sales-context-aware system trained on competitive data.

---

## 9. First 90-Day Roadmap

**Days 1–30 (Foundation):** Auth + team workspaces (users, roles, workspace-level sessions), PDF export, email delivery of completed reports, Salesforce v1 integration (account pull + activity push). Fix tech debt: Alembic migrations, Postgres, Redis pub/sub.

**Days 31–60 (Research Quality):** Multi-angle structured Tavily queries, LinkedIn company scraping, competitor analysis node, confidence scoring per report section, "Research more on X" manual retry UI. Ship mobile-responsive design and a PWA manifest so sellers can use it from a phone before walking into a meeting.

**Days 61–90 (Revenue Signals):** Funding/news alert system (re-run research on saved accounts weekly, surface new signals), Slack/Teams integration for proactive alert delivery, post-meeting debrief loop (transcript → gap analysis → next steps), usage analytics dashboard for managers.

---

## 10. What I Would Change First and Why

**Add multi-user authentication.** Not because it's the most exciting feature — it isn't — but because every other improvement is blocked without it. The CRM integration requires knowing which seller's pipeline to sync. Collaboration requires users. Analytics requires user identity. Billing requires accounts.

More practically: deploying this product at a single company today means all their sellers share a single unauthenticated session list. A new hire's research sessions show up next to the VP's. Competitive prospect research is visible to anyone with the URL. This isn't a product, it's a prototype until auth exists.

The three days to build JWT auth + user-scoped sessions convert this from a demo into something a team could actually deploy to their sales floor — and that is the condition on which every other improvement compounds.
