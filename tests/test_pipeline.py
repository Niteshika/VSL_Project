"""
Basic integration test for the VSL pipeline.
Requires ANTHROPIC_API_KEY to be set.
Run with: python -m pytest tests/ -v
"""
import json
import os

import pytest

SAMPLE_PRODUCT = (
    "NeuroFocus Pro — a daily nootropic supplement that combines lion's mane "
    "mushroom, bacopa monnieri, and L-theanine to help knowledge workers eliminate "
    "brain fog, improve focus for 6+ hours, and recall information faster. "
    "Designed for busy professionals aged 30-50 who need peak cognitive performance "
    "without stimulants or crashes."
)


@pytest.mark.skipif(
    not os.getenv("ANTHROPIC_API_KEY"),
    reason="ANTHROPIC_API_KEY not set",
)
def test_full_pipeline():
    from main import run

    result = run(SAMPLE_PRODUCT)

    assert result["research"], "Research output should not be empty"
    assert result["strategy"], "Strategy output should not be empty"
    assert result["script"], "Script output should not be empty"
    assert result["review"], "Review output should not be empty"
    assert result["final_script"], "Final script should not be empty"

    research = json.loads(result["research"])
    assert "target_audience" in research
    assert "pain_points" in research
    assert isinstance(research["pain_points"], list)

    strategy = json.loads(result["strategy"])
    assert "big_promise" in strategy
    assert "unique_mechanism" in strategy

    review = json.loads(result["review"])
    assert "score" in review
    assert "issues" in review
    assert "revised_script" in review
    assert isinstance(review["score"], (int, float))


def test_state_shape():
    from state import VSLState

    state: VSLState = {
        "product_description": "test",
        "research": "",
        "strategy": "",
        "script": "",
        "review": "",
        "final_script": "",
    }
    assert state["product_description"] == "test"


def test_graph_compiles():
    from graph import build_graph

    compiled = build_graph()
    assert compiled is not None
