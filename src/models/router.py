"""
Multi-model routing.

Each node has different demands on reasoning depth, multimodality, and
sensitivity to mistakes (a code-gen mistake costs a full retry loop; an
intent-parsing mistake just costs one cheap call). We route per-node rather
than using one model everywhere. See README "Model selection rationale" for
the full writeup -- this table is the single source of truth that the
README table is generated from.

Providers are abstracted behind `src/utils/llm_client.py`. Swapping a model
here does not require touching any node code.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelRoute:
    provider: str          # "google" | "openrouter"
    model: str
    temperature: float
    max_output_tokens: int
    reason: str             # short justification, surfaced in README generation


ROUTING_TABLE: dict[str, ModelRoute] = {
    "intent_parser": ModelRoute(
        provider="openrouter",
        model="gemini-2.5-flash",
        temperature=0.1,
        max_output_tokens=512,
        reason=(
            "Pure structured extraction from a short string into a small enum-heavy schema. "
            "No multimodality, low ambiguity, mistakes are cheap to catch downstream. "
            "Cheapest capable model -- this node fires once per run."
        ),
    ),
    "image_analyser": ModelRoute(
        provider="openrouter",
        model="gemini-2.5-flash",
        temperature=0.2,
        max_output_tokens=1024,
        reason=(
            "Needs vision input but the task per-image (caption, role, quality score) is "
            "well-bounded and repeated 8-12x per run, so cost scales with image count. "
            "Flash-tier vision is sufficient; a frontier vision model would be overkill for "
            "'is this a hero shot or a reject' classification."
        ),
    ),
    "storyboard_writer": ModelRoute(
        provider="openrouter",
        model="gemini-2.5-flash",
        temperature=0.6,
        max_output_tokens=1024,
        reason=(
            "This is the single highest-leverage creative-reasoning step: it decides narrative "
            "arc, pacing, and scene order, and every error here propagates through script "
            "generation and possibly several compile-retry cycles. Worth paying for a stronger "
            "model once per run rather than cheaply guessing and re-rendering."
        ),
    ),
    "script_generator": ModelRoute(
        provider="openrouter",
        model="deepseek/deepseek-chat-v3",
        temperature=0.2,
        max_output_tokens=1500,
        reason=(
            "Code generation (TSX/Remotion) benefits from a model with strong code priors more "
            "than from general creativity, and this node can fire multiple times per run "
            "(once per retry). DeepSeek V3 on OpenRouter's free tier gives strong code quality "
            "at near-zero marginal cost per retry, which matters because retries are exactly the "
            "case where cost can spiral."
        ),
    ),
    "compiler_fixer_diagnosis": ModelRoute(
        provider="openrouter",
        model="deepseek/deepseek-chat-v3",
        temperature=0.1,
        max_output_tokens=1024,
        reason=(
            "Diagnosing a compiler error and producing a targeted fix instruction is a narrow, "
            "low-temperature task. Same cheap code-tuned model as the generator keeps the "
            "retry loop inexpensive even at max_retries."
        ),
    ),
    "llm_judge": ModelRoute(
        provider="openrouter",
        model="gemini-2.5-flash",
        temperature=0.0,
        max_output_tokens=1024,
        reason=(
            "Evaluation should not use the same weak model that might share the same blind "
            "spots as a cheap generator. Temperature 0 for reproducible scoring."
        ),
    ),
}
