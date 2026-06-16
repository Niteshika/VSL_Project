from typing import TypedDict


class VSLState(TypedDict):
    product_description: str   # Raw input — never modified downstream
    coordinator_brief: str     # Strategy Coordinator output — structured assignment for all agents
    market_report: str         # Research Agent output — JSON market analysis
    persuasion_brief: str      # Audience & Offer Agent output — JSON persuasion blueprint
    vsl_script: str            # Script Agent output — final conversion-focused VSL script
