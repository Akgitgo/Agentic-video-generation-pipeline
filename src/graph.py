"""
The LangGraph StateGraph.

    intent_parser -> image_analyser -> storyboard_writer -> script_generator
                                                                   |
                                                                   v
                                                          compiler_fixer
                                                          /            \\
                                              (success)  /              \\ (fail, retries left)
                                                        v                v
                                                    renderer        script_generator  (loop)
                                                        |
                                                        v
                                                       END

                                          (fail, retries exhausted)
                                                        |
                                                        v
                                                  failure_report -> END

This module is intentionally the *only* place that knows about edges and
conditionals -- every node function in src/nodes/ is a pure function of
PipelineState in, partial-state dict out, with no knowledge of what comes
before or after it. That's what the brief's "live review" exercise is
testing: adding a new node, or rerouting an edge, should not require
touching node internals.
"""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from src.models.schemas import PipelineFailureReport
from src.nodes.compiler_fixer import compiler_fixer_node
from src.nodes.image_analyser import image_analyser_node
from src.nodes.intent_parser import intent_parser_node
from src.nodes.renderer import renderer_node
from src.nodes.script_generator import script_generator_node
from src.nodes.storyboard_writer import storyboard_writer_node
from src.state import PipelineState


def _failure_report_node(state: PipelineState) -> dict:
    compile_result = state.get("compile_result")
    report = PipelineFailureReport(
        failed_node="compiler_fixer",
        retry_count=state.get("retry_count", 0),
        last_compile_errors=compile_result.errors if compile_result else [],
        summary=(
            f"Exhausted max_retries={state.get('max_retries')} without a compiling script. "
            f"Last error(s): {', '.join(e.message for e in compile_result.errors) if compile_result else 'unknown'}"
        ),
    )
    return {"status": "failed", "failure_report": report}


def _route_after_compile(state: PipelineState) -> str:
    """The retry loop's actual decision point."""
    compile_result = state.get("compile_result")
    if compile_result and compile_result.success:
        return "renderer"
    if state.get("retry_count", 0) >= state.get("max_retries", 3):
        return "failure_report"
    return "script_generator"


def build_graph():
    graph = StateGraph(PipelineState)

    graph.add_node("intent_parser", intent_parser_node)
    graph.add_node("image_analyser", image_analyser_node)
    graph.add_node("storyboard_writer", storyboard_writer_node)
    graph.add_node("script_generator", script_generator_node)
    graph.add_node("compiler_fixer", compiler_fixer_node)
    graph.add_node("renderer", renderer_node)
    graph.add_node("failure_report", _failure_report_node)

    graph.set_entry_point("intent_parser")
    graph.add_edge("intent_parser", "image_analyser")
    graph.add_edge("image_analyser", "storyboard_writer")
    graph.add_edge("storyboard_writer", "script_generator")
    graph.add_edge("script_generator", "compiler_fixer")

    graph.add_conditional_edges(
        "compiler_fixer",
        _route_after_compile,
        {
            "renderer": "renderer",
            "script_generator": "script_generator",
            "failure_report": "failure_report",
        },
    )

    graph.add_edge("renderer", END)
    graph.add_edge("failure_report", END)

    return graph.compile()


def run_pipeline(image_dir: str, user_prompt: str, max_retries: int = 3) -> PipelineState:
    from src.state import initial_state

    app = build_graph()
    final_state = app.invoke(initial_state(image_dir, user_prompt, max_retries=max_retries))
    return final_state
