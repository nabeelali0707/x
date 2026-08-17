# Feature Ticket List
## Autonomous AI Research Posting Agent

**Version:** 1.0
**Date:** 17 August 2026

Estimates are in ideal hours for one developer. Total ≈ 46h, realistically 2–3 weeks part-time, with Phase 0 and Phase 1 observation periods running in parallel with later work.

---

## Epic A — Foundation

### A1 · Repository and environment scaffold
**Est:** 1h · **Blocks:** everything

Create repo, `requirements.txt` (`feedparser`, `tweepy`, `supabase`, `pyyaml`, `sentence-transformers`, `requests`), `config.yaml` per architecture §7, `.env.example`, `.gitignore`.

**Done when:** clean clone + `pip install -r requirements.txt` runs without error; config loads and prints parsed values.

---

### A2 · Supabase project and schema
**Est:** 1.5h · **Depends:** A1

Create Supabase project. Apply `papers` and `runs` DDL from architecture §5, including indexes and the `vector` extension.

**Done when:** both tables exist; a row can be inserted and read from a local script using the service key.

---

### A3 · Storage access layer
**Est:** 2h · **Depends:** A2

`src/store.py` with: `get_seen_ids()`, `upsert_candidates(papers)`, `mark_posted(arxiv_id, tweet_id)`, `mark_skipped(reason)`, `recent_embeddings(n=30)`, `start_run()`, `finish_run(outcome, **fields)`.

**Done when:** each function has a passing test against the live free-tier database.

---

## Epic B — Ingestion

### B1 · arXiv API client
**Est:** 2h · **Depends:** A1

`src/ingest.py` querying the Atom API across configured categories. Parse with `feedparser` into a normalised dataclass. Strip version suffixes from IDs. Set a descriptive User-Agent. Include a 3-second inter-request sleep for multi-query safety.

**Done when:** returns ≥ 50 parsed candidates with non-empty title, abstract, ID, and date.

---

### B2 · Dedupe filter
**Est:** 1h · **Depends:** B1, A3

Filter candidates against `get_seen_ids()`. Version-stripped comparison.

**Done when:** a test seeding 3 known IDs into `papers` confirms those 3 are absent from filter output.

---

### B3 · Heuristic pre-filter
**Est:** 1.5h · **Depends:** B2

Drop survey/review/position papers by title pattern. Drop abstracts under 400 characters. Rank by recency. Return top 10.

**Done when:** given a fixture of 50 abstracts including 5 known surveys, all 5 are excluded.

---

## Epic C — LLM pipeline

### C1 · Provider abstraction
**Est:** 2h · **Depends:** A1

`src/llm.py` exposing `complete(prompt, temperature, n=1) -> list[str]`. Groq and Ollama implementations behind one interface, selected by `config.llm.provider`. Retry with backoff on 429/5xx.

**Done when:** the same call returns valid output under both providers with only a config change.

---

### C2 · Selection prompt and judge
**Est:** 2h · **Depends:** C1, B3

`prompts/select.txt`. Present 10 abstracts, request one arXiv ID plus one-sentence justification. Validate the returned ID exists in the input set; retry on mismatch.

**Done when:** 10 consecutive runs return a valid in-set ID.

---

### C3 · Extraction prompt and parser
**Est:** 3h · **Depends:** C1

`prompts/extract.txt` returning strict JSON per architecture §3 Stage 4. Strip markdown fences before parsing. Retry ×2 on parse failure.

**Done when:** across 20 fixture abstracts, ≥ 18 produce valid parseable JSON with `method` populated.

---

### C4 · Null-limitation skip branch
**Est:** 1h · **Depends:** C3

If `stated_limitation` is null, discard the candidate and re-run extraction on the next-ranked paper. Cap at 5 attempts, then skip the day.

**Done when:** a fixture abstract with no stated limitation causes advancement to the next candidate, logged.

**Why this matters:** PRD R9 requires assessments be grounded in the abstract. Without this branch, a null limitation forces the model to invent one — the exact failure mode this system exists to avoid.

---

### C5 · Write exemplar set
**Est:** 2h · **Depends:** none

Hand-write 8–10 example posts in `prompts/examples.md` demonstrating the target format: mechanism named, number present, assessment grounded, arXiv ID line, no hype vocabulary.

**Done when:** 10 examples exist, each passing every check in D1.

**Note:** written by the operator, not generated. These are the single largest quality lever in the system and cost nothing.

---

### C6 · Drafting prompt
**Est:** 3h · **Depends:** C3, C5

`prompts/draft.txt` taking extracted JSON plus exemplars. Generate 5 candidates at temperature 0.75. Enforce the four-line structure in the prompt.

**Done when:** given a fixture JSON, produces 5 distinct drafts of which ≥ 3 pass validation.

---

## Epic D — Quality gate

### D1 · Deterministic validator
**Est:** 3h · **Depends:** A1 · **Priority:** highest

`src/validate.py` implementing all six checks from architecture §3 Stage 6. Returns `(passed: bool, failures: list[str])`.

**Done when:** unit tests cover each check with a passing and failing case; a draft containing a number absent from its abstract is rejected.

**Why this matters:** this module is the sole barrier between a hallucinated benchmark figure and a public post. It gets the most test coverage in the project.

---

### D2 · Numeric grounding check
**Est:** 2h · **Depends:** D1

Extract numerals from draft; assert each appears in source abstract. Handle formatting variance: `4x`/`4×`/`four times`, `90%`/`90 percent`, thousands separators.

**Done when:** fixture pairs confirm `"4× speedup"` passes against an abstract saying `"4x"`, while `"7× speedup"` is rejected.

---

### D3 · Near-duplicate detection
**Est:** 2h · **Depends:** D1, A3

Embed drafts with `sentence-transformers` (`all-MiniLM-L6-v2`). Cosine similarity against last 30 published. Reject above 0.9. Store embeddings on publish.

**Done when:** a paraphrase of a published post is rejected; an unrelated post passes.

---

### D4 · Candidate selection and retry loop
**Est:** 1.5h · **Depends:** D1, C6

Iterate 5 drafts, take first passing. If none pass, regenerate once. If still none, exit `skipped`.

**Done when:** a forced all-fail scenario produces a clean skip with a logged reason and exit code 0.

---

## Epic E — Publication

### E1 · X developer account and app setup
**Est:** 1h · **Depends:** none · **Blocks:** E2

Verify phone number on the X account. Create Project → App inside it. **Set App permissions to Read and Write before generating tokens.** Generate the four OAuth 1.0a credentials. Configure a spending cap. Write the use-case description accurately.

**Done when:** four credentials stored as Actions secrets; a manual test tweet posts successfully.

**Watch for:** tokens generated before permissions are set are permanently read-only and 403 on every post. Changing permissions afterwards does not repair them — regenerate.

---

### E2 · Publisher module
**Est:** 2h · **Depends:** E1, A3

`src/publish.py` using `tweepy` OAuth 1.0a. On success, write `tweet_id` and `posted_at`. Distinguish error classes per architecture §8: 403-duplicate → warn and exit 0; 403-permissions and 401 → fail loudly; 429 → backoff once.

**Done when:** each error path is exercised against a mock and produces the specified outcome.

---

### E3 · Idempotency guard
**Est:** 1h · **Depends:** E2, A3

At startup, check `runs` for `outcome = 'posted'` within the current UTC day. Exit 0 if found.

**Done when:** running the pipeline twice in one day produces exactly one post and one `runs` row.

---

### E4 · Account disclosure
**Est:** 0.5h · **Depends:** none

Update account bio to state that posts are AI-generated summaries of preprints.

**Done when:** bio is live and matches the registered developer use case.

---

## Epic F — Orchestration

### F1 · Pipeline entrypoint
**Est:** 2h · **Depends:** B2, C4, D4, E3

`src/main.py` wiring all stages. Opens a `runs` row at start, closes it with outcome on every exit path including exceptions. Honours `publish.enabled`.

**Done when:** a single command runs end to end and writes exactly one `runs` row regardless of outcome.

---

### F2 · GitHub Actions workflow
**Est:** 1.5h · **Depends:** F1

`.github/workflows/daily.yml` — cron schedule, `workflow_dispatch` for manual runs, secrets injected as env, non-zero exit on failure.

**Done when:** a manual dispatch completes green; a forced failure shows red in run history.

---

### F3 · Structured logging
**Est:** 1h · **Depends:** F1

Log every stage boundary with candidate counts, selected ID, validation failures, and final outcome, in a form readable in Actions logs.

**Done when:** a full log makes the skip/post decision reconstructible without database access.

---

## Epic G — Human-in-the-loop

### G1 · Telegram notification
**Est:** 1.5h · **Depends:** F1

`src/notify.py` sending the draft, the source abstract link, and validation results to the operator's chat.

**Done when:** a message with full draft context arrives on phone.

---

### G2 · Approval gate
**Est:** 3h · **Depends:** G1, E2

Inline approve/reject buttons. When `require_approval: true`, the pipeline waits on callback. Publish only on approve; log rejections with the draft text.

**Done when:** approving publishes within 30s; rejecting logs and exits 0; no response within a timeout window exits `skipped`.

---

### G3 · Rejection log review
**Est:** 1h · **Depends:** G2

Query and format rejected drafts for prompt-tuning review.

**Done when:** a single command lists all rejections with dates and draft text.

---

## Epic H — Rollout

### H1 · Phase 0 — Shadow week
**Est:** observation · **Depends:** F2

Run 7 days with `publish.enabled: false`. Review logged drafts daily. Iterate prompts and exemplars.

**Exit criteria:** 7 consecutive runs producing drafts the operator would publish unedited.

---

### H2 · Phase 1 — Approval fortnight
**Est:** observation · **Depends:** H1, G2

14 days with `require_approval: true`.

**Exit criteria:** ≥ 90% approved without edit.

---

### H3 · Phase 2 — Autonomous cutover
**Est:** 0.5h · **Depends:** H2

Set `require_approval: false`. Retain Telegram as notification and kill switch.

**Done when:** 7 consecutive unattended posts, zero manual intervention.

---

## Deferred — v2 backlog

| Ticket | Description |
|---|---|
| V1 | Rendered PNG cards via Pillow; enables longer content and better reach |
| V2 | Media upload with v1.1/v2 endpoint fallback |
| V3 | Hacker News points as a selection signal |
| V4 | Hugging Face Daily Papers as a curated source |
| V5 | Weekly digest post |
| V6 | Cross-post fan-out (LinkedIn, Threads, Discord) |

---

## Critical path

```
A1 → A2 → A3 → B1 → B2 → B3 → C1 → C3 → C4 → C6 → D1 → D4 → F1 → F2 → H1
```

C5 (exemplars) and E1 (X developer setup) have no dependencies and should be started immediately in parallel — E1 in particular can stall on phone verification or account review, so beginning it on day one avoids blocking Epic E later.
