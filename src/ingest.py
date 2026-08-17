from __future__ import annotations

import re
import time
from typing import List
from urllib.parse import urlencode

import feedparser
import requests

from src.models import Candidate

ARXIV_ENDPOINT = "https://export.arxiv.org/api/query"
USER_AGENT = "arxiv-research-poster/1.0 (daily single-post summariser; contact via GitHub)"

_ID_RE = re.compile(r"(\d{4}\.\d{4,5})")


def strip_version(arxiv_id: str) -> str:
    """2508.01234v2 -> 2508.01234; also handles full abs URLs."""
    match = _ID_RE.search(arxiv_id)
    return match.group(1) if match else arxiv_id


def _build_query(categories: List[str]) -> str:
    return " OR ".join(f"cat:{c}" for c in categories)


def fetch_candidates(config: dict) -> List[Candidate]:
    arxiv_cfg = config["arxiv"]
    params = {
        "search_query": _build_query(arxiv_cfg["categories"]),
        "sortBy": "submittedDate",
        "sortOrder": "descending",
        "max_results": arxiv_cfg["max_results"],
    }
    url = f"{ARXIV_ENDPOINT}?{urlencode(params)}"

    last_error: Exception | None = None
    for attempt in range(3):
        try:
            resp = requests.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=arxiv_cfg["request_timeout_seconds"],
            )
            resp.raise_for_status()
            return _parse(resp.text)
        except Exception as exc:  # network/HTTP failure
            last_error = exc
            if attempt < 2:
                time.sleep(arxiv_cfg["inter_request_sleep_seconds"] * (attempt + 1))

    raise RuntimeError(f"arXiv unreachable after 3 attempts: {last_error}")


def _parse(atom_xml: str) -> List[Candidate]:
    feed = feedparser.parse(atom_xml)
    candidates: List[Candidate] = []

    for entry in feed.entries:
        arxiv_id = strip_version(entry.get("id", ""))
        title = " ".join(entry.get("title", "").split())
        abstract = " ".join(entry.get("summary", "").split())
        if not (arxiv_id and title and abstract):
            continue

        candidates.append(
            Candidate(
                arxiv_id=arxiv_id,
                title=title,
                abstract=abstract,
                categories=[t.get("term") for t in entry.get("tags", []) if t.get("term")],
                published_date=entry.get("published", "")[:10] or None,
                authors=[a.get("name") for a in entry.get("authors", []) if a.get("name")],
            )
        )

    return candidates
