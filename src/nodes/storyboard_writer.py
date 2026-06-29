"""Agent 2 -- Storyboard Writer.

Retrieves style-guide context for the parsed intent's style bucket, then
writes a structured Storyboard sequencing the *selected* images (not all
images -- the Image Analyser already filtered) into a narrative arc.
"""

from __future__ import annotations

from src.models.schemas import Storyboard
from src.rag.vectorstore import query_style_guide
from src.state import PipelineState
from src.utils.llm_client import call_structured

SYSTEM_PROMPT = """\
You are a video editor writing a shot-by-shot storyboard for an event \
highlight reel. You are given: the parsed VideoIntent, the analysed \
candidate images (already filtered to the usable subset), and retrieved \
style-guide context for the chosen style. Sequence the images into a \
narrative arc (e.g. arrival -> build -> climax -> release -> resolution), \
assigning per-scene timing, captions, transitions, and camera movement \
that are CONSISTENT WITH THE RETRIEVED STYLE GUIDE -- do not invent a \
different pacing or transition style than what was retrieved.\
"""


def storyboard_writer_node(state: PipelineState) -> dict:
    intent = state["video_intent"]
    analyses = [a for a in state["image_analyses"] if a.image_id in set(state["selected_image_ids"])]

    style_chunks = query_style_guide(intent.style_label, n_results=4)
    style_context = "\n".join(f"[{c['id']}] {c['document']}" for c in style_chunks)
    style_chunk_ids = ",".join(c["id"] for c in style_chunks)

    storyboard = call_structured(
        "storyboard_writer",
        Storyboard,
        system_prompt=SYSTEM_PROMPT,
        mock_inputs={
            "intent": intent.model_dump(mode="json"),
            "analyses": [a.model_dump(mode="json") for a in analyses],
            "retrieved_style_context": style_chunk_ids,
        },
        real_user_content=(
            f"VideoIntent: {intent.model_dump_json()}\n\n"
            f"Candidate images: {[a.model_dump_json() for a in analyses]}\n\n"
            f"Retrieved style guide:\n{style_context}"
        ),
    )
    return {"storyboard": storyboard}
