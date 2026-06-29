from src.models.schemas import VideoIntent
from src.nodes.intent_parser import intent_parser_node


def test_intent_parser_distinguishes_cinematic_vs_upbeat():
    cinematic = intent_parser_node(
        {"user_prompt": "Cinematic wedding reel, slow and emotional, warm tones, minimal text"}
    )["video_intent"]
    upbeat = intent_parser_node(
        {"user_prompt": "Upbeat birthday reel, fast cuts, bold captions, energetic"}
    )["video_intent"]

    assert isinstance(cinematic, VideoIntent) and isinstance(upbeat, VideoIntent)
    assert cinematic.style_label == "cinematic"
    assert upbeat.style_label == "upbeat"
    assert cinematic.pacing.value == "slow"
    assert upbeat.pacing.value == "fast"
    assert cinematic.transition_preference != upbeat.transition_preference
    # the two intents must not be coincidentally identical on any field that matters
    assert cinematic.model_dump(exclude={"rationale"}) != upbeat.model_dump(exclude={"rationale"})


def test_intent_parser_defaults_ambiguous_prompt_to_corporate():
    result = intent_parser_node({"user_prompt": "A highlight reel of our product launch event"})["video_intent"]
    assert result.style_label == "corporate"
    assert result.caption_tone.value == "professional"
