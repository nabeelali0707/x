# Technical Architecture
## Autonomous AI Research Posting Agent

**Version:** 1.0
**Date:** 17 August 2026

---

## 1. Architectural stance

This is a **scheduled batch job**, not a service and not an agent framework. It runs once daily, executes a linear pipeline of six stages, writes one row to a database, and exits.

Three consequences follow, and they drive every decision below:

1. **No server.** Nothing needs to stay running between executions.
2. **No orchestration framework.** LangChain, agent loops, and workflow engines add debugging surface without removing work from a linear six-step pipeline.
3. **Statelessness is fine.** All state lives in Postgres. The runtime is disposable.

---

## 2. Stack

| Layer | Choice | Rationale |
|---|---|---|
| Runtime | Python 3.11 | `feedparser` and `tweepy` are the mature libraries here |
| Scheduler | GitHub Actions cron | Free, logs retained, manual re-run button, secret storage built in |
| Database | Supabase Postgres | Free tier; managed; SQL rather than a document store |
| Paper source | arXiv Atom API | Structured, stable, free, no key |
| LLM | Groq free tier (primary), Ollama (fallback) | Cloud-hosted so the runner can reach it; no cost |
| X client | `tweepy` | Handles OAuth 1.0a request signing |
| Review channel | Telegram Bot API | Free, trivial integration, works from phone |

### 2.1 Why Groq over Ollama as primary

Ollama runs locally. A GitHub Actions runner is an ephemeral VM in a datacenter and cannot reach `localhost:11434` on a personal machine. Choosing Ollama as primary would force one of: running the scheduler on an always-on personal machine, exposing Ollama through a tunnel, or renting an 8 GB VPS (~$12–20/month, which exceeds the entire cost budget).

Groq's free tier is cloud-hosted and OpenAI-compatible, preserving the serverless design. Ollama is retained as a documented fallback behind the same interface for local development and provider-outage contingency.

### 2.2 Why not n8n

Evaluated and rejected. The pipeline is linear with a single trigger and a single destination — the shape where scripts win. The genuinely difficult parts (dedupe query, few-shot prompt tuning, numeric grounding regex, embedding similarity) would land in Code nodes regardless, producing the same JavaScript without a debugger, without git diffs, and with hosting to maintain. n8n's real advantages — managed OAuth and built-in approval nodes — are neutralised here by OAuth 1.0a's non-expiring tokens and a simple Telegram integration.

Reconsider if v2 fan-out to four or more destinations materialises.

---

## 3. Pipeline stages

```
[cron 21:00 UTC]
      │
      ▼
┌─────────────────┐
│ 1. INGEST       │  arXiv Atom API → 50 candidates
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. DEDUPE       │  SELECT arxiv_id FROM papers → filter
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. SELECT       │  heuristic filter → LLM judge → 1 paper
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. EXTRACT      │  LLM call #1 → structured JSON facts
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. DRAFT        │  LLM call #2 → 5 candidate posts
└────────┬────────┘
         ▼
┌─────────────────┐
│ 6. VALIDATE     │  deterministic gate (no model)
└────────┬────────┘
         ▼
┌─────────────────┐
│ 7. PUBLISH      │  POST /2/tweets → write result row
└─────────────────┘
```

### Stage 1 — Ingest

```
GET https://export.arxiv.org/api/query
  ?search_query=cat:cs.AI+OR+cat:cs.LG+OR+cat:cs.CL+OR+cat:cs.CV+OR+cat:quant-ph
  &sortBy=submittedDate&sortOrder=descending&max_results=50
```

Returns Atom XML. Parsed with `feedparser`; fields map directly to `id`, `title`, `summary`, `authors`, `published`, `tags`.

**Constraint:** arXiv's terms of use ask for no more than one request every three seconds. Trivially satisfied at one request per day, but any loop over multiple category queries must `sleep(3)` between calls. Set a descriptive User-Agent.

**No HTML scraping anywhere in the system.** The API returns machine-readable data by design; parsing rendered HTML would introduce a fragility that does not need to exist.

### Stage 2 — Dedupe

Single indexed lookup against the `papers` table. Candidates whose base arXiv ID (version suffix stripped — `2508.01234v2` → `2508.01234`) already exists are discarded.

This table is the difference between a system that runs for a year and one that reposts on day nine.

### Stage 3 — Select

Two passes, cheap before expensive:

1. **Heuristic filter.** Drop entries whose titles match survey/review/position patterns. Drop abstracts under 400 characters. Rank remaining by recency. Take top 10.
2. **LLM judge.** Present 10 abstracts, request one ID plus a one-sentence justification.

Framing selection as a bounded choice rather than open-ended generation keeps it well within an 8B model's reliable range.

### Stage 4 — Extract

LLM call #1. Input: one abstract. Output: strict JSON.

```json
{
  "method": "string — what they actually built or changed",
  "headline_number": "string|null — the primary quantitative claim",
  "baseline": "string|null — what it was compared against",
  "stated_limitation": "string|null — a limit the authors themselves state",
  "domain": "string"
}
```

Two reasons this stage exists separately:

- Extraction is a substantially easier task than generation, so small models perform it reliably.
- `stated_limitation == null` is a **skip signal**. If the abstract does not supply grounds for an assessment, the paper cannot satisfy PRD R9 and is discarded in favour of the next candidate. This converts an unanswerable quality problem into a deterministic branch.

### Stage 5 — Draft

LLM call #2. Input: the extracted JSON, the format specification, and 8–10 hand-written exemplars.

Generates **5 candidates** at temperature 0.75. Small models have high output variance; producing volume and filtering deterministically substitutes for model quality.

Format specification enforced in the prompt:
- Sentence 1: what they did, with the mechanism named
- Sentence 2: the result, with the number
- Sentence 3: the assessment, drawn from `stated_limitation`
- Line 4: `arXiv:XXXX.XXXXX`

### Stage 6 — Validate

**Pure code. No model call.** A model cannot be trusted to police itself.

| Check | Implementation |
|---|---|
| Length ≤ 280 | `len()` |
| No banned phrases | Case-insensitive substring list |
| Numeric grounding | Extract all numerals from draft; assert each appears in source abstract |
| No clickable URL | Regex for `https?://` and `www.` |
| Not near-duplicate | Embedding cosine vs last 30 published, threshold 0.9 |
| Contains arXiv ID | Regex `arXiv:\d{4}\.\d{4,5}` |

First candidate passing all checks wins. If all 5 fail, regenerate once. If that fails, exit cleanly with `skipped` status. **A skipped day costs nothing; a wrong claim costs the account.**

### Stage 7 — Publish

```python
client = tweepy.Client(
    consumer_key=..., consumer_secret=...,
    access_token=..., access_token_secret=...,
)
resp = client.create_tweet(text=post_text)
```

Response `data.id` is written to `papers.tweet_id` in the same transaction that marks the paper published.

---

## 4. Authentication

**OAuth 1.0a, not OAuth 2.0 PKCE.**

Posting requires user-context credentials. A Bearer Token authenticates the app but cannot post — this is the most common first-integration failure.

The standard recommendation is OAuth 2.0 PKCE, which is correct for multi-user applications where you cannot obtain a user's credentials directly. This system posts to exactly one account: the operator's own. Under OAuth 1.0a, tokens are generated directly in the developer portal and **do not expire**.

This eliminates the refresh-token rotation failure mode — where a rotated refresh token is not persisted and the bot dies silently within hours — which is the leading cause of death for single-account posting bots.

### Setup order (order is load-bearing)

1. Create Project → create App **inside** the Project. v2 endpoints reject apps not scoped to a Project.
2. User authentication settings → **App permissions: Read and Write**. Callback URL is required by the form but unused; `http://localhost:3000` suffices.
3. **Then** Keys and Tokens → generate Access Token and Secret.

Tokens generated before permissions are set are permanently read-only and return 403 on every post. Changing permissions afterwards does not repair existing tokens — they must be regenerated.

Four secrets result, stored as GitHub Actions repository secrets: `X_API_KEY`, `X_API_SECRET`, `X_ACCESS_TOKEN`, `X_ACCESS_SECRET`.

---

## 5. Data model

```sql
CREATE TABLE papers (
    arxiv_id        TEXT PRIMARY KEY,
    title           TEXT NOT NULL,
    abstract        TEXT NOT NULL,
    categories      TEXT[],
    published_date  DATE,
    first_seen      TIMESTAMPTZ DEFAULT now(),
    status          TEXT NOT NULL DEFAULT 'candidate',
        -- candidate | selected | rejected | posted | failed
    extracted       JSONB,
    draft_text      TEXT,
    posted_at       TIMESTAMPTZ,
    tweet_id        TEXT,
    embedding       VECTOR(384)
);

CREATE INDEX idx_papers_status ON papers(status);
CREATE INDEX idx_papers_posted ON papers(posted_at DESC)
    WHERE status = 'posted';

CREATE TABLE runs (
    id              BIGSERIAL PRIMARY KEY,
    started_at      TIMESTAMPTZ DEFAULT now(),
    finished_at     TIMESTAMPTZ,
    outcome         TEXT,   -- posted | skipped | failed
    candidates_seen INT,
    arxiv_id        TEXT REFERENCES papers(arxiv_id),
    error           TEXT,
    llm_calls       INT,
    x_api_cost_usd  NUMERIC(6,4)
);
```

`runs` is the operational record. Querying outcome distribution over 30 days answers "is this healthy?" directly.

---

## 6. Idempotency

Actions permits manual re-runs, and transient failures produce retries. Without protection, a retry after a successful post would publish twice.

**Guard:** at startup, query `runs` for a row with `outcome = 'posted'` and `started_at` within the current UTC day. If present, exit 0 immediately.

**Backstop:** X rejects identical text with a 403 duplicate-content error. This is treated as a signal that the guard was bypassed, logged as a warning, and exited cleanly rather than as a failure.

---

## 7. Configuration

All configuration in `config.yaml`, committed. All secrets in Actions secrets, never committed.

```yaml
arxiv:
  categories: [cs.AI, cs.LG, cs.CL, cs.CV, quant-ph]
  max_results: 50
llm:
  provider: groq            # groq | ollama
  model: llama-3.1-8b-instant
  temperature: 0.75
  draft_candidates: 5
validation:
  max_length: 280
  similarity_threshold: 0.9
  banned_phrases: [game changer, revolutionary, groundbreaking,
                   changes everything, mind-blowing, the future of]
publish:
  enabled: false            # Phase 0 kill switch
  require_approval: true    # Phase 1 gate
  media_endpoint: v1_1      # v2 media upload still rolling out
```

`publish.enabled` and `require_approval` implement the rollout phases as configuration rather than code branches, so phase transitions are a one-line commit.

---

## 8. Failure modes

| Failure | Detection | Response |
|---|---|---|
| arXiv unreachable | HTTP timeout | Retry ×3 with backoff, then fail run |
| Zero new candidates | Empty post-dedupe set | Exit `skipped`, no alert |
| LLM returns malformed JSON | Parse exception | Retry ×2, then next candidate |
| `stated_limitation` null | Field check | Discard candidate, try next |
| All 5 drafts fail validation | Gate returns empty | Regenerate once, then `skipped` |
| X returns 403 (read-only token) | Status code | Fail run loudly — requires operator action |
| X returns 403 (duplicate) | Error body | Log warning, exit 0 |
| X returns 401 | Status code | Fail loudly — credentials rotated |
| X returns 429 | Status code | Backoff and retry once |
| Supabase unreachable | Connection error | Fail run before any X call |

**Ordering principle:** all database writes that mark a paper as consumed happen *after* a successful X response. A crash mid-run must never leave a paper marked posted when it was not.

Any run ending `failed` exits non-zero, surfacing red in the Actions history.

---

## 9. Repository layout

```
.
├── .github/workflows/daily.yml
├── config.yaml
├── requirements.txt
├── prompts/
│   ├── select.txt
│   ├── extract.txt
│   ├── draft.txt
│   └── examples.md          # hand-written exemplars
├── src/
│   ├── main.py              # pipeline orchestration
│   ├── ingest.py
│   ├── store.py             # Supabase access
│   ├── select.py
│   ├── llm.py               # provider abstraction
│   ├── validate.py
│   ├── publish.py
│   └── notify.py            # Telegram
└── tests/
    ├── test_validate.py     # highest-value tests
    └── fixtures/
```

Prompts live in files, not string literals. Prompt iteration is the dominant activity during Phase 0, and file-based prompts make each change a reviewable diff.

---

## 10. Testing

`validate.py` receives the heaviest coverage. It is pure, deterministic, and is the component standing between a hallucinated benchmark number and a public post.

Fixtures: ~20 saved abstracts with known-good and known-bad draft pairs. Specifically test that a draft containing a number absent from its abstract is rejected — that assertion is the system's core safety property.

Integration tests run against Supabase with `publish.enabled: false`.
