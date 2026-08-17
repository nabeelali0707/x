"""C5 acceptance: every hand-written exemplar must pass the D1 gate.

An exemplar that fails validation teaches the model to produce drafts the
validator will reject, so this test guards the prompt as much as the code.
"""

import pytest

from src.exemplars import load_exemplars
from src.validate import validate

CONFIG = {
    "validation": {
        "max_length": 280,
        "similarity_threshold": 0.9,
        "banned_phrases": [
            "game changer",
            "revolutionary",
            "groundbreaking",
            "changes everything",
            "mind-blowing",
            "the future of",
            "huge",
            "exciting",
        ],
    }
}

EXEMPLARS = load_exemplars()


def test_exemplar_count():
    assert len(EXEMPLARS) == 10


@pytest.mark.parametrize("exemplar", EXEMPLARS, ids=lambda e: e.arxiv_id)
def test_exemplar_passes_validation(exemplar):
    passed, failures = validate(exemplar.post, exemplar.abstract, CONFIG)
    assert passed, failures


@pytest.mark.parametrize("exemplar", EXEMPLARS, ids=lambda e: e.arxiv_id)
def test_exemplar_has_four_line_structure(exemplar):
    lines = [line for line in exemplar.post.splitlines() if line.strip()]
    assert len(lines) == 2, "post should be one prose block plus the arXiv ID line"
    assert lines[-1].startswith("arXiv:")


@pytest.mark.parametrize("exemplar", EXEMPLARS, ids=lambda e: e.arxiv_id)
def test_exemplar_prose_has_three_sentences(exemplar):
    prose = exemplar.post.splitlines()[0]
    assert prose.count(". ") + prose.endswith(".") == 3


@pytest.mark.parametrize("exemplar", EXEMPLARS, ids=lambda e: e.arxiv_id)
def test_exemplar_facts_are_complete(exemplar):
    assert exemplar.facts["method"]
    assert exemplar.facts["stated_limitation"]


@pytest.mark.parametrize("exemplar", EXEMPLARS, ids=lambda e: e.arxiv_id)
def test_exemplar_avoids_first_person(exemplar):
    lowered = exemplar.post.lower()
    for pronoun in (" i ", " we ", " our ", " my "):
        assert pronoun not in f" {lowered} "
