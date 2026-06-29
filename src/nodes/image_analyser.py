"""Agent 1 -- Image Analyser.

Analyses every image in the input folder with a vision model, then selects
the subset worth using in the reel. Selection itself is deterministic
business logic (not an LLM call) once each image has a role + quality
score -- there's no need to pay for an extra LLM round trip to do
'pick the good ones' when that's a sort + threshold.
"""

from __future__ import annotations

import os

from src.models.schemas import ImageAnalysis, ImageRole
from src.state import PipelineState
from src.utils.llm_client import call_structured

SYSTEM_PROMPT = """\
You are a photo editor for an event highlights pipeline. Given a single \
image, produce a short factual caption, the dominant emotion, the \
subjects present, a quality_score from 0-1 (sharpness, framing, exposure, \
redundancy with other shots), and a suggested_role (hero / supporting / \
skip).\
"""

SUPPORTED_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def _list_images(image_dir: str) -> list[str]:
    return sorted(
        os.path.join(image_dir, f)
        for f in os.listdir(image_dir)
        if os.path.splitext(f)[1].lower() in SUPPORTED_EXT
    )


def image_analyser_node(state: PipelineState) -> dict:
    image_paths = _list_images(state["image_dir"])
    analyses: list[ImageAnalysis] = []

    for path in image_paths:
        image_id = os.path.splitext(os.path.basename(path))[0]
        analysis = call_structured(
            "image_analyser",
            ImageAnalysis,
            system_prompt=SYSTEM_PROMPT,
            mock_inputs={"filepath": path, "image_id": image_id},
            real_user_content=f"Analyse the attached image. image_id={image_id}",
            images=[path],
        )
        analyses.append(analysis)

    # Deterministic selection: keep everything that isn't explicitly a
    # 'skip', capped at 10 images to keep the reel from sprawling, biased
    # toward heroes first then highest quality_score.
    keepable = [a for a in analyses if a.suggested_role != ImageRole.SKIP]
    keepable.sort(key=lambda a: (a.suggested_role != ImageRole.HERO, -a.quality_score))
    selected_ids = [a.image_id for a in keepable[:10]]

    return {"image_analyses": analyses, "selected_image_ids": selected_ids}
