"""
FastAPI wrapper for the VSL pipeline.
Exposes the LangGraph pipeline as an HTTP API for the Next.js frontend.

Run with:
    uvicorn api:fastapi_app --port 8000 --reload
"""

import json
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from graph import app as pipeline

fastapi_app = FastAPI(title="VSL Pipeline API", version="1.0.0")

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Maps LangGraph node names → human-readable labels
STAGE_LABELS = {
    "coordinator": "Strategy Coordinator",
    "research": "Research Agent",
    "audience_offer": "Audience & Offer Agent",
    "script": "Script Agent",
}


class GenerateRequest(BaseModel):
    product_description: str


def _try_parse_json(text: str):
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text


def _make_event(payload: dict) -> str:
    """Format a dict as a Server-Sent Event string."""
    return f"data: {json.dumps(payload)}\n\n"


def _build_initial_state(product_description: str) -> dict:
    return {
        "product_description": product_description,
        "coordinator_brief": "",
        "market_report": "",
        "persuasion_brief": "",
        "vsl_script": "",
        "auto_approve_memory": True,
    }


@fastapi_app.get("/health")
def health():
    return {"status": "ok"}


@fastapi_app.post("/generate/stream")
async def generate_stream(request: GenerateRequest):
    """
    Streaming endpoint — yields Server-Sent Events as each agent completes.

    Event types:
      {"type": "stage_start",    "stage": "coordinator", "label": "Strategy Coordinator"}
      {"type": "stage_complete", "stage": "coordinator", "label": "Strategy Coordinator"}
      {"type": "complete",       "vsl_script": "..."}
      {"type": "error",          "message": "..."}
    """
    if not request.product_description.strip():
        raise HTTPException(status_code=400, detail="product_description cannot be empty.")

    initial_state = _build_initial_state(request.product_description)

    # Node order matches graph.py edge definitions
    node_order = ["coordinator", "research", "audience_offer", "script"]

    def event_generator():
        accumulated_state = dict(initial_state)
        node_iter = iter(node_order)

        try:
            for chunk in pipeline.stream(initial_state):
                node_name = list(chunk.keys())[0]
                label = STAGE_LABELS.get(node_name, node_name)

                # Emit start event for the NEXT node before it runs
                try:
                    next_node = next(node_iter)
                    yield _make_event({
                        "type": "stage_start",
                        "stage": next_node,
                        "label": STAGE_LABELS.get(next_node, next_node),
                    })
                except StopIteration:
                    pass

                # Accumulate state from this chunk
                accumulated_state.update(chunk[node_name])

                # Emit completion event for the node that just finished
                yield _make_event({
                    "type": "stage_complete",
                    "stage": node_name,
                    "label": label,
                })

            # All nodes done — send final script
            yield _make_event({
                "type": "complete",
                "vsl_script": accumulated_state.get("vsl_script", ""),
            })

        except Exception as e:
            yield _make_event({"type": "error", "message": str(e)})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable Nginx buffering if behind proxy
        },
    )


# Keep the non-streaming endpoint for programmatic/CLI use
@fastapi_app.post("/generate")
async def generate(request: GenerateRequest):
    if not request.product_description.strip():
        raise HTTPException(status_code=400, detail="product_description cannot be empty.")

    try:
        result = pipeline.invoke(_build_initial_state(request.product_description))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")

    return {
        "vsl_script": result["vsl_script"],
        "coordinator_brief": _try_parse_json(result["coordinator_brief"]),
        "market_report": _try_parse_json(result["market_report"]),
        "persuasion_brief": _try_parse_json(result["persuasion_brief"]),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:fastapi_app", host="0.0.0.0", port=8000, reload=True)
