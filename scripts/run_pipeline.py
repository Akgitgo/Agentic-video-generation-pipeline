#!/usr/bin/env python3
"""
Entry point: run the full FotoOwl image-to-video pipeline.

Usage:
    python scripts/run_pipeline.py --images sample_input_images \\
        --prompt "Cinematic wedding reel, slow and emotional, warm tones, minimal text" \\
        --out sample_output/run_cinematic

Set FOTOOWL_LLM_MODE=real and the relevant API keys (see .env.example) to
use actual Gemini / OpenRouter calls instead of the deterministic mock
implementations. Set FOTOOWL_ATTEMPT_RENDER=1 to attempt a real
`npx remotion render` after a successful compile (requires Node + the
Remotion toolchain installed in ./remotion).
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.graph import run_pipeline  # noqa: E402


def _serialize(obj):
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    if isinstance(obj, list):
        return [_serialize(o) for o in obj]
    return obj


def main():
    parser = argparse.ArgumentParser(description="Run the FotoOwl image-to-video pipeline.")
    parser.add_argument("--images", required=True, help="Path to a folder of input images.")
    parser.add_argument("--prompt", required=True, help="Free-text creative brief.")
    parser.add_argument("--out", required=True, help="Output directory for the pipeline trace.")
    parser.add_argument("--max-retries", type=int, default=3)
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)

    print(f"Running pipeline on '{args.images}' with prompt: {args.prompt!r}")
    final_state = run_pipeline(args.images, args.prompt, max_retries=args.max_retries)

    storyboard_path = os.path.join(args.out, "storyboard.json")
    with open(storyboard_path, "w") as f:
        json.dump(_serialize(final_state.get("storyboard")), f, indent=2)

    if final_state.get("remotion_script"):
        script_path = os.path.join(args.out, "composition.tsx")
        with open(script_path, "w") as f:
            f.write(final_state["remotion_script"].tsx_source)

    final_state_path = os.path.join(args.out, "final_state.json")
    serializable_state = {k: _serialize(v) for k, v in final_state.items()}
    with open(final_state_path, "w") as f:
        json.dump(serializable_state, f, indent=2, default=str)

    print(f"status: {final_state.get('status')}")
    print(f"retry_count: {final_state.get('retry_count')}")
    print(f"wrote: {storyboard_path}, {final_state_path}")
    if final_state.get("status") == "failed":
        print("FAILURE REPORT:", final_state["failure_report"].summary)
        sys.exit(1)


if __name__ == "__main__":
    main()
