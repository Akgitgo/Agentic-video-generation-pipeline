import src.utils.llm_client as llm_client
from src.graph import run_pipeline


def _strip_img_import(storyboard, retrieved_snippets, _orig):
    result = _orig(storyboard, retrieved_snippets)
    result["tsx_source"] = result["tsx_source"].replace("Img, ", "")
    return result


def test_compiler_retry_loop_recovers_within_budget(image_dir, monkeypatch):
    orig = llm_client._mock_script_generator
    calls = {"n": 0}

    def flaky(storyboard, retrieved_snippets):
        calls["n"] += 1
        if calls["n"] <= 2:
            return _strip_img_import(storyboard, retrieved_snippets, orig)
        return orig(storyboard, retrieved_snippets)

    monkeypatch.setattr(llm_client, "_mock_script_generator", flaky)

    final = run_pipeline(image_dir, "Cinematic wedding reel, slow and emotional", max_retries=3)

    assert final["status"] == "compiled_no_render"
    assert final["compile_result"].success is True
    assert final["retry_count"] == 2
    assert calls["n"] == 3
    # the fix instruction that reached the final (successful) generation call
    # must reference the actual error, not a generic retry message
    assert "Img" in (final.get("last_fix_instruction") or "")


def test_compiler_retry_exhausts_and_fails_gracefully(image_dir, monkeypatch):
    orig = llm_client._mock_script_generator

    def always_broken(storyboard, retrieved_snippets):
        return _strip_img_import(storyboard, retrieved_snippets, orig)

    monkeypatch.setattr(llm_client, "_mock_script_generator", always_broken)

    final = run_pipeline(image_dir, "Corporate highlights, professional tone", max_retries=2)

    assert final["status"] == "failed"
    assert final["retry_count"] == 2
    assert final["failure_report"] is not None
    assert final["failure_report"].failed_node == "compiler_fixer"
    assert len(final["failure_report"].last_compile_errors) > 0
    # pipeline must not have crashed -- it should reach END with a clean report
    assert "render_result" not in final or final.get("status") == "failed"
