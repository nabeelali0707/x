from src.models import Candidate
from src.select import dedupe, heuristic_filter

CONFIG = {
    "selection": {
        "heuristic_top_n": 10,
        "min_abstract_length": 400,
        "survey_title_patterns": [
            r"\bsurvey\b",
            r"\breview\b",
            r"\bposition paper\b",
        ],
    }
}


def make(arxiv_id, title="A concrete method for X", abstract=None, date="2026-08-17"):
    return Candidate(
        arxiv_id=arxiv_id,
        title=title,
        abstract=abstract if abstract is not None else "x" * 500,
        categories=["cs.AI"],
        published_date=date,
    )


def test_dedupe_removes_seen_ids():
    candidates = [make(f"2508.0000{i}") for i in range(5)]
    result = dedupe(candidates, {"2508.00001", "2508.00003"})
    assert [c.arxiv_id for c in result] == ["2508.00000", "2508.00002", "2508.00004"]


def test_dedupe_ignores_version_suffix():
    candidates = [make("2508.01234v2")]
    assert dedupe(candidates, {"2508.01234"}) == []


def test_heuristic_drops_surveys():
    surveys = [
        make("2508.10001", title="A Survey of Diffusion Models"),
        make("2508.10002", title="Deep Learning: A Review"),
        make("2508.10003", title="A Position Paper on Scaling"),
        make("2508.10004", title="SURVEY on Quantum Error Correction"),
        make("2508.10005", title="Reinforcement Learning: a review of methods"),
    ]
    real = [make(f"2508.2000{i}") for i in range(5)]
    result = heuristic_filter(surveys + real, CONFIG)
    assert {c.arxiv_id for c in result} == {c.arxiv_id for c in real}


def test_heuristic_drops_short_abstracts():
    short = make("2508.30001", abstract="too short")
    long = make("2508.30002")
    result = heuristic_filter([short, long], CONFIG)
    assert [c.arxiv_id for c in result] == ["2508.30002"]


def test_heuristic_ranks_by_recency_and_caps_at_top_n():
    candidates = [make(f"2508.4{i:04d}", date=f"2026-08-{(i % 28) + 1:02d}") for i in range(30)]
    result = heuristic_filter(candidates, CONFIG)
    assert len(result) == 10
    dates = [c.published_date for c in result]
    assert dates == sorted(dates, reverse=True)
