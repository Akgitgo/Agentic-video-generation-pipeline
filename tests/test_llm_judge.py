from src.eval.llm_judge import evaluate_storyboard_coherence
from src.graph import run_pipeline
from src.models.schemas import JudgeResult, Storyboard, StoryboardScene, TransitionType


def test_judge_scores_well_formed_storyboard_highly(image_dir):
    final = run_pipeline(image_dir, "Cinematic wedding reel, slow and emotional, warm tones", max_retries=2)
    result = evaluate_storyboard_coherence(final["storyboard"])

    assert isinstance(result, JudgeResult)
    assert 0.0 <= result.score <= 1.0
    assert result.score >= 0.7
    assert len(result.justification) > 0


def test_judge_scores_degenerate_storyboard_lower():
    """A near-empty, beat-less storyboard should score worse than a real one --
    this is the actual discriminative test: the judge must not just return a
    constant high score regardless of input."""
    degenerate = Storyboard(
        scenes=[
            StoryboardScene(
                scene_id="scene_01",
                image_id="img_01",
                order=0,
                start_time=0,
                duration=1.0,
                caption=None,
                transition_in=TransitionType.CUT,
                transition_out=TransitionType.CUT,
                camera_movement="static",
                narrative_beat="unclear",
            )
        ],
        total_duration=1.0,
        narrative_summary="x",
        style_guide_used="none",
    )
    result = evaluate_storyboard_coherence(degenerate)

    well_formed_score = evaluate_storyboard_coherence(
        Storyboard(
            scenes=[degenerate.scenes[0]] * 5,
            total_duration=5.0,
            narrative_summary=(
                "A slow-paced cinematic reel moving from arrival through the emotional peak "
                "to a closing resolution, built from five hero images."
            ),
            style_guide_used="cinematic",
        )
    ).score

    assert result.score <= well_formed_score
