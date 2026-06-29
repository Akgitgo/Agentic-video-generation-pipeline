from src.graph import run_pipeline


def test_storyboard_pacing_reflects_intent(image_dir):
    cinematic = run_pipeline(image_dir, "Cinematic wedding reel, slow and emotional, warm tones", max_retries=2)
    upbeat = run_pipeline(image_dir, "Upbeat birthday reel, fast cuts, bold captions, energetic", max_retries=2)

    cin_sb, up_sb = cinematic["storyboard"], upbeat["storyboard"]

    avg_cin = cin_sb.total_duration / len(cin_sb.scenes)
    avg_up = up_sb.total_duration / len(up_sb.scenes)

    # cinematic (slow) scenes must run noticeably longer per scene than upbeat (fast) scenes
    assert avg_cin > avg_up * 1.5


def test_low_quality_image_excluded_from_selection(image_dir):
    final = run_pipeline(image_dir, "Corporate highlights, professional tone, subtle transitions", max_retries=2)
    selected = set(final["selected_image_ids"])
    assert "img_11_blurry_reject" not in selected


def test_storyboard_scene_count_capped_at_ten(image_dir):
    final = run_pipeline(image_dir, "Corporate highlights, professional tone", max_retries=2)
    assert len(final["storyboard"].scenes) <= 10
    assert len(final["selected_image_ids"]) <= 10
