from __future__ import annotations

import json
import logging
import re
from typing import List, Optional, Sequence

from src import exemplars, prompts
from src.models import Candidate, ExtractedFacts

log = logging.getLogger(__name__)

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)
_OBJECT_RE = re.compile(r"\{.*\}", re.DOTALL)

REQUIRED_KEYS = {"method", "headline_number", "baseline", "stated_limitation", "domain"}


class ExtractionError(RuntimeError):
    pass


def _coerce_null(value):
    """Small models emit the string "null" and "N/A" as often as real nulls."""
    if value is None:
        return None
    text = str(value).strip()
    if text.lower() in {"null", "none", "n/a", "na", "not stated", ""}:
        return None
    return text


def parse_extraction(raw: str) -> ExtractedFacts:
    stripped = _FENCE_RE.sub("", raw.strip())
    match = _OBJECT_RE.search(stripped)
    if not match:
        raise ExtractionError("no JSON object in response")

    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise ExtractionError(f"invalid JSON: {exc}") from exc

    if not isinstance(data, dict):
        raise ExtractionError("response was not a JSON object")

    missing = REQUIRED_KEYS - data.keys()
    if missing:
        raise ExtractionError(f"missing keys: {sorted(missing)}")

    method = _coerce_null(data["method"])
    if not method:
        raise ExtractionError("method is empty")

    return ExtractedFacts(
        method=method,
        headline_number=_coerce_null(data["headline_number"]),
        baseline=_coerce_null(data["baseline"]),
        stated_limitation=_coerce_null(data["stated_limitation"]),
        domain=_coerce_null(data["domain"]) or "unspecified",
    )


def extract(candidate: Candidate, provider, config: dict) -> ExtractedFacts:
    prompt = prompts.load("extract.txt").format(abstract=candidate.abstract)
    last_error: Optional[Exception] = None

    for attempt in range(config["llm"]["extract_max_retries"] + 1):
        raw = provider.complete(prompt, temperature=0.1, n=1)[0]
        try:
            return parse_extraction(raw)
        except ExtractionError as exc:
            last_error = exc
            log.warning("extraction parse failed for %s (attempt %d): %s",
                        candidate.arxiv_id, attempt + 1, exc)

    raise ExtractionError(f"extraction failed for {candidate.arxiv_id}: {last_error}")


def extract_first_usable(
    candidates: Sequence[Candidate], provider, config: dict
) -> Optional[tuple[Candidate, ExtractedFacts]]:
    """C4: advance past candidates whose abstract states no limitation.

    A null stated_limitation means the abstract cannot ground an assessment
    (PRD R9). Drafting anyway would force the model to invent one — the exact
    failure this system exists to prevent — so the candidate is discarded.
    """
    max_attempts = config["llm"]["null_limitation_max_attempts"]

    for candidate in candidates[:max_attempts]:
        try:
            facts = extract(candidate, provider, config)
        except ExtractionError:
            log.info("skipping %s: extraction failed", candidate.arxiv_id)
            continue

        if facts.stated_limitation is None:
            log.info("skipping %s: no stated limitation in abstract", candidate.arxiv_id)
            continue

        return candidate, facts

    log.warning("no candidate yielded a usable extraction within %d attempts", max_attempts)
    return None


def clean_draft(raw: str) -> str:
    """Strip the wrappers small models add around a bare post."""
    text = raw.strip()
    text = re.sub(r"^```[a-z]*\s*|\s*```$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^(?:post|output|here(?:'s| is) the post)\s*:\s*", "", text,
                  flags=re.IGNORECASE)
    text = text.strip()
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        text = text[1:-1]
    return "\n".join(line.strip() for line in text.strip().splitlines() if line.strip())


def draft(
    candidate: Candidate, facts: ExtractedFacts, provider, config: dict
) -> List[str]:
    """Generate N candidate posts. Volume plus deterministic filtering
    substitutes for model quality (architecture Stage 5)."""
    prompt = prompts.load("draft.txt").format(
        examples=exemplars.render_for_prompt(),
        facts=json.dumps(facts.__dict__, ensure_ascii=False),
        arxiv_id=f"arXiv:{candidate.arxiv_id}",
    )
    raw_drafts = provider.complete(
        prompt,
        temperature=config["llm"]["temperature"],
        n=config["llm"]["draft_candidates"],
    )
    return [clean_draft(d) for d in raw_drafts]
