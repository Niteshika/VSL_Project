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

    assert result["coordinator_brief"], "Coordinator brief should not be empty"
    assert result["market_report"], "Market report should not be empty"
    assert result["persuasion_brief"], "Persuasion brief should not be empty"
    assert result["vsl_script"], "VSL script should not be empty"

    coordinator = json.loads(result["coordinator_brief"])
    assert "product_summary" in coordinator
    assert "core_value_proposition" in coordinator
    assert "research_assignment" in coordinator
    assert "audience_offer_assignment" in coordinator
    assert "script_assignment" in coordinator

    market_report = json.loads(result["market_report"])
    assert "competitors" in market_report
    assert "customer_pain_points" in market_report
    assert "market_positioning" in market_report
    assert "objections" in market_report
    assert "existing_solutions_tried" in market_report

    persuasion_brief = json.loads(result["persuasion_brief"])
    assert "icp" in persuasion_brief
    assert "core_desire" in persuasion_brief
    assert "unique_mechanism" in persuasion_brief
    assert "offer_structure" in persuasion_brief

    vsl_script = result["vsl_script"]
    for section in ["## HOOK", "## PROBLEM", "## AGITATION", "## SOLUTION",
                    "## PROOF", "## OFFER", "## CTA"]:
        assert section in vsl_script, f"VSL script missing section: {section}"


def test_state_shape():
    from state import VSLState

    state: VSLState = {
        "product_description": "test",
        "coordinator_brief": "",
        "market_report": "",
        "persuasion_brief": "",
        "vsl_script": "",
    }
    assert state["product_description"] == "test"


def test_graph_compiles():
    from graph import build_graph

    compiled = build_graph()
    assert compiled is not None
