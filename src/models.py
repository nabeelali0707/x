from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Candidate:
    arxiv_id: str
    title: str
    abstract: str
    categories: List[str]
    published_date: Optional[str]
    authors: List[str] = field(default_factory=list)


@dataclass
class ExtractedFacts:
    method: str
    headline_number: Optional[str]
    baseline: Optional[str]
    stated_limitation: Optional[str]
    domain: str
