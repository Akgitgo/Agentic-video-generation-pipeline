from src.rag.vectorstore import query_remotion_snippets, query_style_guide


def test_style_guide_retrieval_stays_within_requested_bucket():
    results = query_style_guide("upbeat", n_results=4)
    ids = [r["id"] for r in results]
    assert len(results) == 4
    assert all(r["metadata"]["style"] == "upbeat" for r in results)
    assert "upbeat_visual" in ids and "upbeat_transitions" in ids


def test_remotion_snippet_retrieval_surfaces_correct_error_pattern():
    results = query_remotion_snippets("Img is not defined missing import component", n_results=3)
    top_ids = [r["id"] for r in results]
    assert "remotion_common_error_undefined_component" in top_ids


def test_remotion_snippet_retrieval_for_fade_transition():
    results = query_remotion_snippets("fade transition between scenes opacity", n_results=3)
    top_ids = [r["id"] for r in results]
    assert "remotion_interpolate_fade" in top_ids
