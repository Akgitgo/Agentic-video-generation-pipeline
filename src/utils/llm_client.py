"""
Single chokepoint for every LLM call in the pipeline.

Two modes, selected by the FOTOOWL_LLM_MODE env var:

  - "mock" (default, and what the test suite forces via conftest.py):
        No network, no API keys. Returns deterministic, schema-valid
        Pydantic objects derived from the actual inputs (not hardcoded
        constants) so that "two different prompts produce two different
        outputs" is genuinely exercised even in mock mode.

  - "real":
        Routes to Google's Gemini API (`google-genai`, matching the
        pattern used in the Drought-Smart Crop Planner project) or to
        OpenRouter (OpenAI-compatible client) per src/models/router.py,
        using each provider's structured-output / JSON-schema mode.
        Requires GOOGLE_API_KEY and/or OPENROUTER_API_KEY.

No node anywhere does its own free-text parsing. If you are tempted to add
a `.split()` or regex on a raw LLM string, that logic belongs here, behind
a Pydantic schema, not in a node.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import re
from typing import Any, Optional, Type, TypeVar

from pydantic import BaseModel

from src.models.router import ROUTING_TABLE

T = TypeVar("T", bound=BaseModel)


def _mode() -> str:
    return os.environ.get("FOTOOWL_LLM_MODE", "mock").lower()


def _seed_from(*parts: str) -> random.Random:
    """Deterministic per-input RNG so mock outputs vary with input but are
    reproducible across runs (important for the test suite)."""
    h = hashlib.sha256("||".join(parts).encode("utf-8")).hexdigest()
    return random.Random(int(h[:16], 16))


# ---------------------------------------------------------------------------
# Mock implementations: one per node, deterministic w.r.t. real input content
# ---------------------------------------------------------------------------

def _mock_intent_parser(user_prompt: str) -> dict[str, Any]:
    p = user_prompt.lower()

    if any(k in p for k in ["wedding", "cinematic", "emotional", "romantic"]):
        style_label, pacing, tone, transition = "cinematic", "slow", "warm_personal", "subtle"
        visual_style = "warm tones, low contrast, golden-hour grade"
    elif any(k in p for k in ["birthday", "upbeat", "energetic", "fun", "party"]):
        style_label, pacing, tone, transition = "upbeat", "fast", "bold_playful", "bold"
        visual_style = "high saturation, punchy contrast, bright highlights"
    else:
        style_label, pacing, tone, transition = "corporate", "medium", "professional", "minimal"
        visual_style = "neutral grade, clean, subtle vignette"

    # let explicit words in the prompt override the bucket defaults
    if "slow" in p:
        pacing = "slow"
    elif "fast" in p:
        pacing = "fast"
    if "minimal" in p and "text" in p:
        tone = "minimal_elegant"

    rng = _seed_from(user_prompt)
    duration = rng.choice([30, 45, 60])

    return dict(
        style_label=style_label,
        pacing=pacing,
        visual_style=visual_style,
        caption_tone=tone,
        transition_preference=transition,
        target_duration_seconds=duration,
        music_energy="high" if pacing == "fast" else ("low" if pacing == "slow" else "medium"),
        rationale=f"Derived from prompt keywords mapping to the '{style_label}' style bucket.",
    )


def _mock_image_analyser(filepath: str, image_id: str) -> dict[str, Any]:
    rng = _seed_from(filepath)
    name = os.path.basename(filepath).lower()

    if "reject" in name or "blurry" in name:
        role, quality, emotion = "skip", round(rng.uniform(0.1, 0.3), 2), "neutral"
    elif any(k in name for k in ["kiss", "vows", "ring"]):
        role, quality, emotion = "hero", round(rng.uniform(0.85, 0.98), 2), "tender"
    elif any(k in name for k in ["dance", "cheer", "laugh"]):
        role, quality, emotion = "hero", round(rng.uniform(0.8, 0.95), 2), "energetic"
    else:
        role, quality, emotion = "supporting", round(rng.uniform(0.5, 0.8), 2), "joyful"

    subjects_pool = ["people", "venue", "decor", "crowd", "couple"]
    subjects = rng.sample(subjects_pool, k=rng.randint(1, 3))

    caption = re.sub(r"[_\-]+", " ", os.path.splitext(name)[0]).strip()

    return dict(
        image_id=image_id,
        filepath=filepath,
        caption=caption,
        dominant_emotion=emotion,
        subjects=subjects,
        quality_score=quality,
        suggested_role=role,
        notes=None,
    )


def _mock_storyboard_writer(
    intent: dict, analyses: list[dict], retrieved_style_context: str
) -> dict[str, Any]:
    usable = [a for a in analyses if a["suggested_role"] != "skip"]
    usable.sort(key=lambda a: (a["suggested_role"] != "hero", -a["quality_score"]))

    pacing = intent["pacing"]
    per_scene = {"slow": 5.0, "medium": 3.5, "fast": 2.0}[pacing]
    transition_pool = {
        "minimal": ["cut"],
        "subtle": ["fade", "cut"],
        "bold": ["zoom", "wipe", "slide"],
    }[intent["transition_preference"]]

    rng = _seed_from(intent["style_label"], pacing, *[a["image_id"] for a in usable])

    scenes = []
    t = 0.0
    beats = ["arrival", "build", "climax", "release", "resolution"]
    for i, a in enumerate(usable):
        dur = per_scene * (1.4 if a["suggested_role"] == "hero" else 1.0)
        scenes.append(
            dict(
                scene_id=f"scene_{i+1:02d}",
                image_id=a["image_id"],
                order=i,
                start_time=round(t, 2),
                duration=round(dur, 2),
                caption=(a["caption"].title() if intent["caption_tone"] != "none" else None),
                transition_in="cut" if i == 0 else rng.choice(transition_pool),
                transition_out=rng.choice(transition_pool),
                camera_movement=rng.choice(["static", "slow_zoom_in", "slow_zoom_out"]),
                narrative_beat=beats[min(i, len(beats) - 1)] if i < len(beats) else "epilogue",
            )
        )
        t += dur

    return dict(
        scenes=scenes,
        total_duration=round(t, 2),
        narrative_summary=(
            f"A {pacing}-paced {intent['style_label']} reel moving from arrival through the "
            f"emotional/energetic peak to a closing resolution, built from {len(scenes)} of "
            f"{len(analyses)} candidate images."
        ),
        style_guide_used=retrieved_style_context,
    )


_TSX_TEMPLATE = """\
import {{AbsoluteFill, Sequence, Img, staticFile, useCurrentFrame, useVideoConfig, interpolate}} from 'remotion';

const SCENES = {scenes_json};

const CaptionOverlay: React.FC<{{caption: string | null}}> = ({{caption}}) => {{
  if (!caption) return null;
  return (
    <div style={{{{position: 'absolute', bottom: 80, width: '100%', textAlign: 'center',
                  color: 'white', fontSize: 48, fontFamily: 'sans-serif',
                  textShadow: '0 2px 8px rgba(0,0,0,0.6)'}}}}>
      {{caption}}
    </div>
  );
}};

export const {composition_id}: React.FC = () => {{
  const {{fps}} = useVideoConfig();
  return (
    <AbsoluteFill style={{{{backgroundColor: 'black'}}}}>
      {{SCENES.map((scene, i) => (
        <Sequence
          key={{scene.scene_id}}
          from={{Math.round(scene.start_time * fps)}}
          durationInFrames={{Math.round(scene.duration * fps)}}
        >
          <Img src={{staticFile(`${{scene.image_id}}.jpg`)}} style={{{{width: '100%', height: '100%', objectFit: 'cover'}}}} />
          <CaptionOverlay caption={{scene.caption}} />
        </Sequence>
      ))}}
    </AbsoluteFill>
  );
}};
"""


def _mock_script_generator(storyboard: dict, retrieved_snippets: list[str]) -> dict[str, Any]:
    composition_id = "FotoOwlReel"
    scenes_json = json.dumps(storyboard["scenes"])
    tsx = _TSX_TEMPLATE.format(composition_id=composition_id, scenes_json=scenes_json)
    fps = 30
    duration_in_frames = int(round(storyboard["total_duration"] * fps))
    return dict(
        composition_id=composition_id,
        tsx_source=tsx,
        fps=fps,
        width=1080,
        height=1920,
        duration_in_frames=duration_in_frames,
        remotion_snippets_used=retrieved_snippets,
    )


def _mock_fix_plan(compile_errors: list[dict], retrieved_snippet_id: Optional[str]) -> dict[str, Any]:
    msg = compile_errors[0]["message"] if compile_errors else "unknown error"
    return dict(
        diagnosis=f"Static analysis flagged: {msg}",
        relevant_remotion_snippet_id=retrieved_snippet_id,
        fix_instruction=f"Regenerate the composition fixing: {msg}. Re-check imports and JSX syntax.",
    )


def _mock_llm_judge(storyboard_summary: str, scene_count: int) -> dict[str, Any]:
    score = 0.9 if scene_count >= 4 and len(storyboard_summary) > 40 else 0.5
    return dict(score=score, justification="Mock judge: arc has a clear beginning/middle/end and enough scenes.")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def call_structured(
    node_name: str,
    response_model: Type[T],
    *,
    system_prompt: str = "",
    mock_inputs: Optional[dict[str, Any]] = None,
    real_user_content: Any = None,
    images: Optional[list[str]] = None,
) -> T:
    """
    Make a structured-output LLM call for `node_name`.

    mock_inputs: kwargs forwarded to the node-specific mock function above.
                 Required (and only used) when FOTOOWL_LLM_MODE=mock.
    real_user_content / images: used only in real mode.
    """
    if _mode() == "mock":
        data = _dispatch_mock(node_name, mock_inputs or {})
        return response_model.model_validate(data)

    return _call_real(node_name, response_model, system_prompt, real_user_content, images)


def _dispatch_mock(node_name: str, kwargs: dict[str, Any]) -> dict[str, Any]:
    dispatch = {
        "intent_parser": _mock_intent_parser,
        "image_analyser": _mock_image_analyser,
        "storyboard_writer": _mock_storyboard_writer,
        "script_generator": _mock_script_generator,
        "compiler_fixer_diagnosis": _mock_fix_plan,
        "llm_judge": _mock_llm_judge,
    }
    if node_name not in dispatch:
        raise ValueError(f"No mock implementation registered for node '{node_name}'")
    return dispatch[node_name](**kwargs)


def _call_real(
    node_name: str,
    response_model: Type[T],
    system_prompt: str,
    user_content: Any,
    images: Optional[list[str]],
) -> T:
    route = ROUTING_TABLE.get(node_name)
    if route is None:
        raise ValueError(f"No routing entry for node '{node_name}'")

    if route.provider == "google":
        try:
            return _call_google(route, response_model, system_prompt, user_content, images)
        except Exception as e:
            if os.environ.get("OPENROUTER_API_KEY"):
                print(f"\nWARNING: Direct Google API call for '{node_name}' failed: {e}")
                print("Falling back to OpenRouter...\n")
                return _call_openrouter(route, response_model, system_prompt, user_content, images)
            raise e
    elif route.provider == "openrouter":
        return _call_openrouter(route, response_model, system_prompt, user_content, images)
    raise ValueError(f"Unknown provider '{route.provider}'")


def _call_google(route, response_model: Type[T], system_prompt: str, user_content: Any, images):
    """Real call via google-genai, mirroring the pattern from the
    Drought-Smart Crop Planner project: native structured output via
    response_schema, no manual JSON parsing."""
    from google import genai  # local import: optional dependency, only needed in real mode
    from google.genai import types

    api_key = os.environ["GOOGLE_API_KEY"]
    client = genai.Client(api_key=api_key)

    parts: list[Any] = []
    if images:
        for path in images:
            with open(path, "rb") as f:
                parts.append(types.Part.from_bytes(data=f.read(), mime_type="image/jpeg"))
    parts.append(str(user_content))

    response = client.models.generate_content(
        model=route.model,
        contents=parts,
        config={
            "system_instruction": system_prompt,
            "temperature": route.temperature,
            "max_output_tokens": route.max_output_tokens,
            "response_mime_type": "application/json",
            "response_schema": response_model,
        },
    )
    return response_model.model_validate_json(response.text)


def _clean_json_string(s: str) -> str:
    s = s.strip()
    if s.startswith("```json"):
        s = s[7:]
    elif s.startswith("```"):
        s = s[3:]
    if s.endswith("```"):
        s = s[:-3]
    return s.strip()


def _call_openrouter(route, response_model: Type[T], system_prompt: str, user_content: Any, images: Optional[list[str]] = None):
    """Real call via OpenRouter's OpenAI-compatible API, using JSON-schema
    response_format for structured output, with support for base64 images."""
    from openai import OpenAI  # local import: optional dependency, only needed in real mode
    import base64

    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPENROUTER_API_KEY"])

    model_name = route.model
    translation_map = {
        "gemini-2.0-flash": "google/gemini-2.5-flash",
        "gemini-2.5-pro": "google/gemini-2.5-pro",
    }
    model_name = translation_map.get(model_name, model_name)
    if "/" not in model_name:
        model_name = f"google/{model_name}"

    content_parts = []
    if images:
        for img_path in images:
            with open(img_path, "rb") as f:
                b64_data = base64.b64encode(f.read()).decode("utf-8")
            content_parts.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{b64_data}"
                }
            })
    content_parts.append({
        "type": "text",
        "text": str(user_content)
    })

    completion = client.chat.completions.create(
        model=model_name,
        temperature=route.temperature,
        max_tokens=route.max_output_tokens,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": content_parts},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": response_model.__name__,
                "schema": response_model.model_json_schema(),
            },
        },
    )
    raw_content = completion.choices[0].message.content or ""
    cleaned_content = _clean_json_string(raw_content)
    return response_model.model_validate_json(cleaned_content)
