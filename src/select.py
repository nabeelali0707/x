from __future__ import annotations

import logging
import re
from typing import Iterable, List, Optional, Sequence

from src import prompts
from src.ingest import strip_version
from src.models import Candidate

log = logging.getLogger(__name__)

_ID_LINE_RE = re.compile(r"^\s*ID:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
_WHY_LINE_RE = re.compile(r"^\s*WHY:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)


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


def _render_candidates(candidates: Sequence[Candidate]) -> str:
    return "\n\n".join(
        f"[{i + 1}] ID: {c.arxiv_id}\nTITLE: {c.title}\nABSTRACT: {c.abstract}"
        for i, c in enumerate(candidates)
    )


def judge(candidates: Sequence[Candidate], provider, config: dict) -> Optional[Candidate]:
    """Ask the model to pick one paper; reject any ID not in the input set."""
    if not candidates:
        return None

    by_id = {c.arxiv_id: c for c in candidates}
    prompt = prompts.load("select.txt").format(
        count=len(candidates), candidates=_render_candidates(candidates)
    )

    for attempt in range(config["llm"]["select_max_retries"] + 1):
        response = provider.complete(prompt, temperature=0.2, n=1)[0]
        id_match = _ID_LINE_RE.search(response)
        if id_match:
            chosen = strip_version(id_match.group(1))
            if chosen in by_id:
                why = _WHY_LINE_RE.search(response)
                log.info(
                    "selected %s — %s", chosen, why.group(1) if why else "(no justification)"
                )
                return by_id[chosen]
            log.warning("judge returned out-of-set ID %r (attempt %d)", chosen, attempt + 1)
        else:
            log.warning("judge response missing ID line (attempt %d)", attempt + 1)

    log.warning("judge failed after retries; falling back to top-ranked candidate")
    return candidates[0]
