from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, List, Optional, Sequence

from supabase import Client, create_client

from src.config import get_env
from src.models import Candidate


class Store:
    def __init__(self, client: Optional[Client] = None):
        self.client = client or create_client(
            get_env("SUPABASE_URL"), get_env("SUPABASE_SERVICE_KEY")
        )

    def get_seen_ids(self) -> set[str]:
        resp = self.client.table("papers").select("arxiv_id").execute()
        return {row["arxiv_id"] for row in resp.data}

    def upsert_candidates(self, candidates: Sequence[Candidate]) -> int:
        if not candidates:
            return 0
        rows = [
            {
                "arxiv_id": c.arxiv_id,
                "title": c.title,
                "abstract": c.abstract,
                "categories": c.categories,
                "published_date": c.published_date,
                "status": "candidate",
            }
            for c in candidates
        ]
        self.client.table("papers").upsert(rows, on_conflict="arxiv_id").execute()
        return len(rows)

    def save_extraction(self, arxiv_id: str, extracted: dict) -> None:
        self.client.table("papers").update(
            {"extracted": extracted, "status": "selected"}
        ).eq("arxiv_id", arxiv_id).execute()

    def mark_posted(
        self,
        arxiv_id: str,
        tweet_id: str,
        draft_text: str,
        embedding: Optional[List[float]] = None,
    ) -> None:
        payload = {
            "status": "posted",
            "tweet_id": tweet_id,
            "draft_text": draft_text,
            "posted_at": datetime.now(timezone.utc).isoformat(),
        }
        if embedding is not None:
            payload["embedding"] = embedding
        self.client.table("papers").update(payload).eq("arxiv_id", arxiv_id).execute()

    def mark_rejected(self, arxiv_id: str) -> None:
        self.client.table("papers").update({"status": "rejected"}).eq(
            "arxiv_id", arxiv_id
        ).execute()

    def recent_embeddings(self, n: int = 30) -> List[List[float]]:
        resp = (
            self.client.table("papers")
            .select("embedding")
            .eq("status", "posted")
            .order("posted_at", desc=True)
            .limit(n)
            .execute()
        )
        return [row["embedding"] for row in resp.data if row.get("embedding")]

    def posted_today(self) -> bool:
        start_of_day = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        resp = (
            self.client.table("runs")
            .select("id")
            .eq("outcome", "posted")
            .gte("started_at", start_of_day.isoformat())
            .limit(1)
            .execute()
        )
        return bool(resp.data)

    def start_run(self) -> int:
        resp = self.client.table("runs").insert({}).execute()
        return resp.data[0]["id"]

    def finish_run(self, run_id: int, outcome: str, **fields) -> None:
        payload = {
            "outcome": outcome,
            "finished_at": datetime.now(timezone.utc).isoformat(),
            **fields,
        }
        self.client.table("runs").update(payload).eq("id", run_id).execute()
