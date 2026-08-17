-- Initial schema for the autonomous research posting agent.
-- Apply via the Supabase SQL editor or psql.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS papers (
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

CREATE INDEX IF NOT EXISTS idx_papers_status ON papers(status);
CREATE INDEX IF NOT EXISTS idx_papers_posted ON papers(posted_at DESC)
    WHERE status = 'posted';

CREATE TABLE IF NOT EXISTS runs (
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

CREATE INDEX IF NOT EXISTS idx_runs_started ON runs(started_at DESC);
