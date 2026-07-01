from typing import TypedDict


class VSLState(TypedDict, total=False):
    product_description: str   # Raw input — never modified downstream
    coordinator_brief: str     # Strategy Coordinator output — structured assignment for all agents
    market_report: str         # Research Agent output — JSON market analysis
    persuasion_brief: str      # Audience & Offer Agent output — JSON persuasion blueprint
    vsl_script: str            # Script Agent output — validated Video JSON, pretty-printed (string)
    vsl_video: dict            # Script Agent output — validated Video as a dict (render-ready)
    auto_approve_memory: bool  # If True, memory updates are saved without terminal prompt (server mode)
