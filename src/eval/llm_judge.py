"""
LLM-as-judge: narrative coherence eval for a generated Storyboard.

This is a genuine eval, not a unit-test reimplementation of the generator's
own logic -- it asks a model (routed separately, see router.py's
"llm_judge" entry, deliberately a stronger model at temperature 0) to score
whether the storyboard's scene sequence actually reads as a coherent arc:
does it open with an establishing beat, build toward a recognizable peak,
and resolve, rather than just being a quality-sorted pile of scenes.
"""

from __future__ import annotations

from src.models.schemas import JudgeResult, Storyboard
from src.utils.llm_client import call_structured

JUDGE_SYSTEM_PROMPT = """\
You are evaluating a video storyboard for narrative coherence. Score 0-1: \
does the scene sequence read as a coherent arc (clear opening, build, \
peak, resolution) rather than an arbitrary ordering of clips? Penalize \
storyboards that front-load every high-energy scene or that have no \
discernible shape. Justify the score in one sentence.\
"""


def evaluate_storyboard_coherence(storyboard: Storyboard) -> JudgeResult:
    beats = [s.narrative_beat for s in storyboard.scenes]
    return call_structured(
        "llm_judge",
        JudgeResult,
        system_prompt=JUDGE_SYSTEM_PROMPT,
        mock_inputs={
            "storyboard_summary": storyboard.narrative_summary,
            "scene_count": len(storyboard.scenes),
        },
        real_user_content=(
            f"Narrative summary: {storyboard.narrative_summary}\n"
            f"Scene count: {len(storyboard.scenes)}\n"
            f"Narrative beats in order: {beats}\n"
            f"Full storyboard: {storyboard.model_dump_json()}"
        ),
    )
