"""Agent 5 -- Renderer.

Triggers the actual Remotion render once compilation has succeeded. This
node is intentionally defensive: rendering needs a real Node/Remotion
toolchain and headless Chromium, which is a heavier, slower, more
environment-sensitive step than anything upstream. If FOTOOWL_ATTEMPT_RENDER
is not set, or the render fails, the pipeline still exits with a clear,
structured RenderResult and a successfully-compiled script on disk --
exactly the "exit gracefully" behavior the brief asks for, just on the
render step rather than the compile step.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess

from src.models.schemas import RenderResult
from src.state import PipelineState

REMOTION_PROJECT_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "remotion")


def _write_remotion_project(script, image_dir: str, selected_image_ids: list[str]) -> str:
    src_dir = os.path.join(REMOTION_PROJECT_DIR, "src")
    public_dir = os.path.join(REMOTION_PROJECT_DIR, "public")
    os.makedirs(src_dir, exist_ok=True)
    os.makedirs(public_dir, exist_ok=True)

    comp_path = os.path.join(src_dir, f"{script.composition_id}.tsx")
    with open(comp_path, "w") as f:
        f.write(script.tsx_source)

    # stage the selected images into public/ as <image_id>.jpg, matching
    # the staticFile() lookup pattern used in the generated TSX
    for image_id in selected_image_ids:
        for ext in (".jpg", ".jpeg", ".png", ".webp"):
            src_path = os.path.join(image_dir, image_id + ext)
            if os.path.exists(src_path):
                shutil.copyfile(src_path, os.path.join(public_dir, f"{image_id}.jpg"))
                break

    root_path = os.path.join(src_dir, "Root.tsx")
    with open(root_path, "w") as f:
        f.write(
            f"""import {{Composition}} from 'remotion';
import {{{script.composition_id}}} from './{script.composition_id}';

export const RemotionRoot: React.FC = () => {{
  return (
    <Composition
      id="{script.composition_id}"
      component={{{script.composition_id}}}
      durationInFrames={{{script.duration_in_frames}}}
      fps={{{script.fps}}}
      width={{{script.width}}}
      height={{{script.height}}}
    />
  );
}};
"""
        )
    return comp_path


def renderer_node(state: PipelineState) -> dict:
    script = state["remotion_script"]

    if os.environ.get("FOTOOWL_ATTEMPT_RENDER", "0") != "1":
        return {
            "render_result": RenderResult(
                attempted=False,
                success=False,
                skipped_reason=(
                    "FOTOOWL_ATTEMPT_RENDER is not set. Compilation succeeded and the composition "
                    "was written to disk; actual `remotion render` was skipped (see README for how "
                    "to enable it -- requires a full Remotion + headless Chromium toolchain)."
                ),
            ),
            "status": "compiled_no_render",
        }

    try:
        _write_remotion_project(script, state["image_dir"], state.get("selected_image_ids", []))
        output_path = os.path.join(REMOTION_PROJECT_DIR, "out", f"{script.composition_id}.mp4")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        cmd = ["npx", "remotion", "render", "src/index.ts", script.composition_id, output_path]

        # Remotion normally downloads its own headless-Chrome on first run from
        # storage.googleapis.com. In network-restricted environments (including
        # this sandbox) that domain isn't reachable. If a pre-fetched browser
        # binary is available (see README "Render bonus" section for how this
        # was obtained), point Remotion at it explicitly; otherwise fall back
        # to Remotion's own default behavior.
        browser_executable = os.environ.get("FOTOOWL_REMOTION_BROWSER")
        if browser_executable and os.path.exists(browser_executable):
            cmd += [f"--browser-executable={browser_executable}", "--gl=swiftshader"]

        proc = subprocess.run(
            cmd,
            cwd=REMOTION_PROJECT_DIR,
            capture_output=True,
            encoding="utf-8",
            timeout=600,
            shell=platform.system() == "Windows",
        )
        success = proc.returncode == 0 and os.path.exists(output_path)
        return {
            "render_result": RenderResult(
                attempted=True,
                success=success,
                output_path=output_path if success else None,
                log_excerpt=(proc.stdout[-1500:] + "\n" + proc.stderr[-1500:]),
            ),
            "status": "rendered" if success else "compiled_no_render",
        }
    except Exception as e:  # noqa: BLE001 -- render is best-effort, must not crash the graph
        return {
            "render_result": RenderResult(attempted=True, success=False, log_excerpt=str(e)),
            "status": "compiled_no_render",
        }
