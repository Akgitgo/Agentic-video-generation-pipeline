"""
Structured-output contracts for every agent in the pipeline.

Hard rule enforced across the whole codebase: no node ever parses free-text
out of an LLM response. Every LLM call in src/utils/llm_client.py is given
one of these Pydantic models as its `response_schema`, and the provider's
structured-output / JSON-mode feature is used to guarantee the shape. If a
provider response fails schema validation it is treated as a node failure,
not silently coerced.
"""

from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# 1. Intent parsing (User prompt -> VideoIntent)
# ---------------------------------------------------------------------------

class Pacing(str, Enum):
    SLOW = "slow"
    MEDIUM = "medium"
    FAST = "fast"


class TransitionPreference(str, Enum):
    MINIMAL = "minimal"          # hard cuts, almost no transition FX
    SUBTLE = "subtle"            # crossfades, gentle slides
    BOLD = "bold"                # wipes, zooms, dynamic motion


class CaptionTone(str, Enum):
    NONE = "none"
    MINIMAL_ELEGANT = "minimal_elegant"
    WARM_PERSONAL = "warm_personal"
    BOLD_PLAYFUL = "bold_playful"
    PROFESSIONAL = "professional"


class VideoIntent(BaseModel):
    """The single structured artifact every downstream agent reads from.

    Produced once, at the start of the graph, from the raw user prompt.
    No other node is allowed to re-interpret prompt text directly.
    """

    style_label: Literal["cinematic", "upbeat", "corporate"] = Field(
        ..., description="Closest matching style bucket, used as the RAG retrieval key."
    )
    pacing: Pacing
    visual_style: str = Field(..., description="Free description of color grade / mood, e.g. 'warm, low-contrast, golden-hour'.")
    caption_tone: CaptionTone
    transition_preference: TransitionPreference
    target_duration_seconds: int = Field(..., ge=15, le=120)
    music_energy: Literal["low", "medium", "high"] = "medium"
    rationale: str = Field(..., description="1-2 sentence justification tying the fields back to the raw prompt.")


# ---------------------------------------------------------------------------
# 2. Image analysis
# ---------------------------------------------------------------------------

class ImageRole(str, Enum):
    HERO = "hero"               # strong candidate for a featured/long scene
    SUPPORTING = "supporting"   # good filler / transition material
    SKIP = "skip"                # low quality, redundant, or off-brief


class ImageAnalysis(BaseModel):
    image_id: str
    filepath: str
    caption: str = Field(..., description="Short factual description of the image content.")
    dominant_emotion: Literal["joyful", "tender", "energetic", "formal", "neutral"]
    subjects: list[str]
    quality_score: float = Field(..., ge=0.0, le=1.0)
    suggested_role: ImageRole
    notes: Optional[str] = None


class ImageAnalysisBatch(BaseModel):
    analyses: list[ImageAnalysis]


# ---------------------------------------------------------------------------
# 3. Storyboard
# ---------------------------------------------------------------------------

class TransitionType(str, Enum):
    CUT = "cut"
    FADE = "fade"
    SLIDE = "slide"
    ZOOM = "zoom"
    WIPE = "wipe"


class StoryboardScene(BaseModel):
    scene_id: str
    image_id: str
    order: int
    start_time: float = Field(..., ge=0)
    duration: float = Field(..., ge=0.01)
    caption: Optional[str] = None
    transition_in: TransitionType
    transition_out: TransitionType
    camera_movement: Literal["static", "slow_zoom_in", "slow_zoom_out", "pan_left", "pan_right"]
    narrative_beat: str = Field(..., description="What story role this scene plays, e.g. 'arrival', 'climax', 'resolution'.")


class Storyboard(BaseModel):
    scenes: list[StoryboardScene]
    total_duration: float
    narrative_summary: str = Field(..., description="2-3 sentence arc description used later for the LLM-judge eval.")
    style_guide_used: str = Field(..., description="Identifier of the retrieved RAG style chunk(s) that informed this storyboard.")


# ---------------------------------------------------------------------------
# 4. Script generation
# ---------------------------------------------------------------------------

class RemotionScript(BaseModel):
    composition_id: str
    tsx_source: str = Field(..., description="Full contents of the generated Remotion composition .tsx file.")
    fps: int = 30
    width: int = 1080
    height: int = 1920
    duration_in_frames: int
    remotion_snippets_used: list[str] = Field(
        default_factory=list, description="IDs of RAG remotion snippet chunks referenced while writing this script."
    )


# ---------------------------------------------------------------------------
# 5. Compile / fix loop
# ---------------------------------------------------------------------------

class CompileErrorDetail(BaseModel):
    message: str
    file: Optional[str] = None
    line: Optional[int] = None
    snippet: Optional[str] = None


class CompileResult(BaseModel):
    success: bool
    errors: list[CompileErrorDetail] = Field(default_factory=list)
    raw_stdout: str = ""
    raw_stderr: str = ""


class FixPlan(BaseModel):
    """Structured output of the Compiler & Fixer's *reasoning* step, before
    it hands a targeted instruction back to the Script Generator."""

    diagnosis: str = Field(..., description="What specifically is wrong, in plain terms.")
    relevant_remotion_snippet_id: Optional[str] = None
    fix_instruction: str = Field(..., description="Targeted instruction for the Script Generator's next attempt.")


# ---------------------------------------------------------------------------
# 6. Render
# ---------------------------------------------------------------------------

class RenderResult(BaseModel):
    attempted: bool
    success: bool
    output_path: Optional[str] = None
    log_excerpt: Optional[str] = None
    skipped_reason: Optional[str] = None


# ---------------------------------------------------------------------------
# 7. Failure report (terminal state when retries exhausted)
# ---------------------------------------------------------------------------

class PipelineFailureReport(BaseModel):
    failed_node: str
    retry_count: int
    last_compile_errors: list[CompileErrorDetail]
    summary: str


# ---------------------------------------------------------------------------
# 8. LLM-as-judge evaluation
# ---------------------------------------------------------------------------

class JudgeResult(BaseModel):
    score: float = Field(..., ge=0.0, le=1.0, description="Narrative coherence score, 0=incoherent, 1=excellent arc.")
    justification: str
