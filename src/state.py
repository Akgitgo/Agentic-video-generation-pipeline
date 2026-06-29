"""
Shared state for the LangGraph StateGraph.

Every node receives the full PipelineState and returns a partial dict of
updates (the standard LangGraph reducer pattern). Nothing is passed between
nodes via globals, closures, or side files -- this dict is the single
source of truth, which is what makes the retry loop and the live-review
"add a node" exercise tractable.
"""

from __future__ import annotations

from typing import Optional, TypedDict

from src.models.schemas import (
    CompileResult,
    ImageAnalysis,
    PipelineFailureReport,
    RemotionScript,
    RenderResult,
    Storyboard,
    VideoIntent,
)


class PipelineState(TypedDict, total=False):
    # ---- input ----
    image_dir: str
    user_prompt: str
    max_retries: int

    # ---- agent 0: intent parser ----
    video_intent: VideoIntent

    # ---- agent 1: image analyser ----
    image_analyses: list[ImageAnalysis]
    selected_image_ids: list[str]

    # ---- agent 2: storyboard writer ----
    storyboard: Storyboard

    # ---- agent 3: script generator ----
    remotion_script: RemotionScript
    last_fix_instruction: Optional[str]

    # ---- agent 4: compiler & fixer ----
    compile_result: CompileResult
    retry_count: int

    # ---- agent 5: renderer ----
    render_result: RenderResult

    # ---- terminal ----
    status: str  # "rendered" | "compiled_no_render" | "failed"
    failure_report: Optional[PipelineFailureReport]


def initial_state(image_dir: str, user_prompt: str, max_retries: int = 3) -> PipelineState:
    return PipelineState(
        image_dir=image_dir,
        user_prompt=user_prompt,
        max_retries=max_retries,
        retry_count=0,
        last_fix_instruction=None,
        status="running",
        failure_report=None,
    )
