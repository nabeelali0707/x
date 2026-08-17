from __future__ import annotations

import re
from typing import Iterable, List, Sequence, Set

from src.ingest import strip_version
from src.models import Candidate


def dedupe(candidates: Sequence[Candidate], seen_ids: Iterable[str]) -> List[Candidate]:
    seen = {strip_version(i) for i in seen_ids}
    return [c for c in candidates if strip_version(c.arxiv_id) not in seen]


def heuristic_filter(candidates: Sequence[Candidate], config: dict) -> List[Candidate]:
    cfg = config["selection"]
    patterns = [re.compile(p, re.IGNORECASE) for p in cfg["survey_title_patterns"]]
    min_len = cfg["min_abstract_length"]

    kept = [
        c
        for c in candidates
        if len(c.abstract) >= min_len
        and not any(p.search(c.title) for p in patterns)
    ]

    kept.sort(key=lambda c: c.published_date or "", reverse=True)
    return kept[: cfg["heuristic_top_n"]]
