from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import List

from src import prompts

_EXAMPLE_RE = re.compile(
    r"^## Example \d+\s*"
    r".*?### ABSTRACT\s*(?P<abstract>.*?)\s*"
    r"### FACTS\s*```json\s*(?P<facts>\{.*?\})\s*```\s*"
    r"### POST\s*```\s*(?P<post>.*?)\s*```",
    re.DOTALL | re.MULTILINE,
)

_ARXIV_RE = re.compile(r"arXiv:(\d{4}\.\d{4,5})")


@dataclass(frozen=True)
class Exemplar:
    abstract: str
    facts: dict
    post: str

    @property
    def arxiv_id(self) -> str:
        match = _ARXIV_RE.search(self.post)
        return match.group(1) if match else "unknown"


def load_exemplars() -> List[Exemplar]:
    text = prompts.load("examples.md")
    return [
        Exemplar(
            abstract=m.group("abstract").strip(),
            facts=json.loads(m.group("facts")),
            post=m.group("post").strip(),
        )
        for m in _EXAMPLE_RE.finditer(text)
    ]


def render_for_prompt() -> str:
    """Few-shot block: facts in, post out. Abstracts stay out of the prompt."""
    blocks = []
    for i, ex in enumerate(load_exemplars(), start=1):
        blocks.append(
            f"EXAMPLE {i}\nFACTS: {json.dumps(ex.facts, ensure_ascii=False)}\nPOST:\n{ex.post}"
        )
    return "\n\n".join(blocks)
