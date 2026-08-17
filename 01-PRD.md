# Product Requirements Document
## Autonomous AI Research Posting Agent

**Version:** 1.0
**Date:** 17 August 2026
**Status:** Draft
**Owner:** _(you)_

---

## 1. Summary

An unattended agent that publishes one post per day to X, summarising a newly released research paper in AI, computer science, or quantum computing. Each post states what the paper did, what result it claims, and one grounded assessment of the claim's limits.

The account functions as a news wire, not a personality. There is no persona, no first-person voice, and no engagement behaviour — it publishes and stops.

---

## 2. Problem

Roughly 300–600 papers per day land in the arXiv categories relevant to AI and quantum computing. Almost nobody outside a research group reads the daily listings. The people who would benefit — engineers, students, technically literate followers of the field — encounter this work weeks later, filtered through press coverage that overstates results.

Existing automated accounts in this space fail in one of two ways. Either they dump every paper indiscriminately, which is unreadable, or they generate hype ("this changes everything") that misrepresents preprints as settled findings.

The gap is a feed that is **selective, factual, and honest about uncertainty**.

---

## 3. Goals

| # | Goal | Measure |
|---|---|---|
| G1 | Publish reliably, unattended | ≥ 27 posts in a 30-day month |
| G2 | Never publish a factual error | 0 posts containing a number absent from the source abstract |
| G3 | Never repeat a paper | 0 duplicate arXiv IDs in published history |
| G4 | Read as human-written | ≥ 90% of drafts approvable without edit during review phase |
| G5 | Stay near-free to operate | ≤ $10/month total infrastructure cost |

### Non-goals

- Replying, liking, following, or any engagement automation
- Threads or multi-post breakdowns
- Images or media (deferred to v2 — see §9)
- Serving other users' accounts
- Reading or analysing other users' X data
- Full paper ingestion (abstracts only)

---

## 4. Users

**Primary — the follower.** A technically literate person who wants to know what actually happened in AI research this week without reading arXiv listings or trusting tech press. They will unfollow immediately if the account sounds like marketing.

**Secondary — the operator (you).** Wants the system to run without daily attention, to fail loudly rather than silently, and to be cheap enough to leave running indefinitely.

---

## 5. Product requirements

### 5.1 Content selection

- **R1.** Pull candidates daily from arXiv categories `cs.AI`, `cs.LG`, `cs.CL`, `cs.CV`, `quant-ph`.
- **R2.** Retrieve at least 50 candidates per run so selection has a real pool.
- **R3.** Exclude any paper whose arXiv ID appears in published history.
- **R4.** Select exactly one paper per run.
- **R5.** Selection should favour papers with a concrete claimed result over surveys, position papers, and incremental benchmark entries.
- **R6.** If no candidate has a usable abstract, skip the day rather than publish something weak.

### 5.2 Post content

- **R7.** Every post follows a fixed three-part structure: what they did → what resulted → one assessment.
- **R8.** Every post contains at least one concrete number or named mechanism from the abstract.
- **R9.** The assessment must be grounded in the abstract — a stated limitation, an untested condition, or a missing baseline. Speculation beyond the source text is not permitted.
- **R10.** Every post ends with the arXiv ID in plain text (`arXiv:2508.01234`), not a clickable URL.
- **R11.** Preprint status must be reflected in the language. "A new paper reports" is acceptable; "researchers have proven" is not.
- **R12.** Posts must be ≤ 280 characters.

### 5.3 Quality gate

- **R13.** Every draft passes deterministic validation before publication. Validation is code, not a model call.
- **R14.** Any number appearing in the draft must appear in the source abstract.
- **R15.** A banned-phrase list is enforced (game changer, revolutionary, groundbreaking, changes everything, mind-blowing, the future of, huge, exciting).
- **R16.** Drafts with cosine similarity > 0.9 against the last 30 published posts are rejected.
- **R17.** On validation failure, regenerate up to 2 times, then skip the day.

### 5.4 Publication

- **R18.** Publish to a single X account via API, one post per calendar day.
- **R19.** Posts must contain no clickable URL (cost requirement — see §7).
- **R20.** A run that fails must exit non-zero and be visible in the operator's job history.
- **R21.** A re-run of an already-successful day must not double-post.

### 5.5 Disclosure

- **R22.** The account bio must state that posts are AI-generated summaries of preprints.
- **R23.** The developer app's registered use case must accurately describe this behaviour.

---

## 6. Rollout phases

The system is not launched autonomous. Each phase gates the next.

**Phase 0 — Shadow (1 week).**
Full pipeline runs, output prints to logs only. Nothing reaches X. Purpose: discover that draft quality is worse than expected and fix the prompt before anyone sees it.
*Exit criteria:* 7 consecutive runs producing drafts the operator considers publishable.

**Phase 1 — Human approval (2 weeks).**
Drafts are sent to the operator via Telegram with approve/reject/edit buttons. Only approved drafts publish.
*Exit criteria:* ≥ 90% approved without edit across 14 days.

**Phase 2 — Autonomous.**
The approval step becomes opt-in. Drafts publish directly. Telegram is retained as a notification and kill switch.

---

## 7. Cost model

| Component | Cost |
|---|---|
| arXiv API | Free |
| LLM inference (Groq free tier or self-hosted Ollama) | $0 |
| GitHub Actions (~30 runs/month, ~2 min each) | Free tier |
| Supabase Postgres | Free tier |
| **X API — post creation, no URL** | **$0.015 × 30 ≈ $0.45/month** |
| X API — if a URL were included | $0.20 × 30 = $6.00/month |

**Total target: under $1/month.**

The $0.015 vs $0.20 split is the single largest cost driver in the system and is the reason R10 and R19 specify plain-text arXiv IDs rather than links. A spending cap must be configured in the X developer console to bound runaway-loop risk.

---

## 8. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Model fabricates a benchmark number | Reputational; misinforms readers | R14 numeric grounding check |
| Model produces hype language | Account reads as spam | R15 banned-phrase gate; enforced post structure |
| Assessment is vacuous filler | Worse than no opinion | Assessment must cite a stated limitation (R9); null limitation → skip paper |
| X API credentials break silently | Silent outage | OAuth 1.0a non-expiring tokens; non-zero exit on failure (R20) |
| Duplicate post | Visible sloppiness; X rejects identical text | Published-history table checked pre-selection (R3) |
| X pricing changes again | Cost overrun | Spending cap configured; cost re-checked quarterly |
| Free LLM tier removed or throttled | Pipeline stalls | Provider abstracted behind one interface; Ollama fallback |

---

## 9. Deferred to v2

- **Rendered image cards.** A generated PNG containing the paper title and finding. Improves reach and lets the card carry more text than 280 characters. Deferred to keep v1 scope tight.
- **Additional ranking signals.** Hacker News points and Hugging Face Daily Papers as popularity inputs to selection.
- **Cross-posting.** LinkedIn, Threads, Discord webhook via a fan-out layer.
- **Weekly digest.** A Sunday roundup of the week's papers.

---

## 10. Open questions

1. Post time — which slot maximises reach for a technical audience?
2. Should papers from major labs be weighted up in selection, or does that make the feed predictable?
3. Should the account ever post nothing for multiple consecutive days, or is a lower-quality post preferable to silence?
