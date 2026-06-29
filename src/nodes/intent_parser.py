"""Agent 0 -- Intent Parser.

Not one of the five named agents in the brief, but the brief mandates it
runs "before any other agent" (3.2), so it sits as the first real node in
the graph, ahead of Image Analyser. Converts the raw free-text prompt into
the single VideoIntent object every other node reads from.
"""

from __future__ import annotations

from src.models.schemas import VideoIntent
from src.state import PipelineState
from src.utils.llm_client import call_structured

SYSTEM_PROMPT = """\
You are a video-production creative director. Given a free-text client \
brief for an event highlight reel, extract a structured VideoIntent: the \
closest style bucket (cinematic / upbeat / corporate), pacing, a short \
visual-style description, caption tone, transition preference, and a \
target duration in seconds (15-120). Be decisive even on ambiguous briefs \
-- pick the closest bucket and justify it in `rationale`.\
"""


def intent_parser_node(state: PipelineState) -> dict:
    prompt = state["user_prompt"]
    intent = call_structured(
        "intent_parser",
        VideoIntent,
        system_prompt=SYSTEM_PROMPT,
        mock_inputs={"user_prompt": prompt},
        real_user_content=prompt,
    )
    return {"video_intent": intent}
