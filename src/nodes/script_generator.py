"""Agent 3 -- Script Generator.

Retrieves Remotion API snippets relevant to the transition/camera-movement
vocabulary actually used in the storyboard, then writes the composition.
On a retry pass (state["last_fix_instruction"] set by the Compiler &
Fixer), that targeted instruction is folded into the generation call so
the retry is a *fix*, not a blind re-roll.
"""

from __future__ import annotations

from src.models.schemas import RemotionScript
from src.rag.vectorstore import query_remotion_snippets
from src.state import PipelineState
from src.utils.llm_client import call_structured

SYSTEM_PROMPT = """\
You are a Remotion (React video) engineer. Given a Storyboard and \
retrieved Remotion API reference snippets, write a single valid .tsx \
composition file implementing every scene's timing, transition, and \
camera movement.

Strict rules for image rendering:
1. Always use Remotion's <Img> component (imported from 'remotion'), never a raw HTML <img> tag.
2. Always wrap image paths in staticFile(...) (imported from 'remotion').
3. Image source paths must resolve to the public directory using the filename `<image_id>.jpg` (e.g. src={staticFile(`${scene.image_id}.jpg`)} or src={staticFile("img_10_candid_laugh.jpg")}).

Use only the patterns shown in the retrieved snippets. \
If a fix_instruction is provided, it describes exactly what was wrong \
with the previous attempt -- address it directly rather than rewriting \
unrelated parts of the file.\
"""


def _retrieval_query_for_storyboard(storyboard) -> str:
    transitions = {s.transition_in.value for s in storyboard.scenes} | {
        s.transition_out.value for s in storyboard.scenes
    }
    movements = {s.camera_movement for s in storyboard.scenes}
    return "remotion " + " ".join(transitions) + " transition " + " ".join(movements) + " camera movement caption overlay"


def script_generator_node(state: PipelineState) -> dict:
    storyboard = state["storyboard"]
    fix_instruction = state.get("last_fix_instruction")

    query = _retrieval_query_for_storyboard(storyboard)
    if fix_instruction:
        query = f"{fix_instruction} {query}"

    snippets = query_remotion_snippets(query, n_results=4)
    snippet_ids = [s["id"] for s in snippets]
    snippet_context = "\n\n".join(f"[{s['id']}] {s['document']}" for s in snippets)

    script = call_structured(
        "script_generator",
        RemotionScript,
        system_prompt=SYSTEM_PROMPT,
        mock_inputs={
            "storyboard": storyboard.model_dump(mode="json"),
            "retrieved_snippets": snippet_ids,
        },
        real_user_content=(
            f"Storyboard: {storyboard.model_dump_json()}\n\n"
            f"Retrieved Remotion snippets:\n{snippet_context}\n\n"
            f"Fix instruction (if any): {fix_instruction or 'none -- first attempt'}"
        ),
    )
    return {"remotion_script": script}
