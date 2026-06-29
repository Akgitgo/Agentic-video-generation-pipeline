"""Agent 4 -- Compiler & Fixer.

Writes the generated script to disk and runs it through the real
TypeScript-AST-based static checker in scripts/compiler_check.js. On
failure, retrieves the Remotion snippet most relevant to the *specific*
error text, asks the LLM to produce a targeted FixPlan, and writes
`last_fix_instruction` back into state so the Script Generator's next
pass is a fix, not a blind retry. The graph's conditional edge (see
graph.py) is what actually decides whether to loop back or give up --
this node's job is only to report state honestly.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile

from src.models.schemas import CompileErrorDetail, CompileResult, FixPlan
from src.rag.vectorstore import query_remotion_snippets
from src.state import PipelineState
from src.utils.llm_client import call_structured

_CHECKER_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "scripts", "compiler_check.js")

FIX_SYSTEM_PROMPT = """\
You are debugging a generated Remotion .tsx file. You are given the \
compile error(s) and the single most relevant Remotion API snippet. \
Produce a precise diagnosis and a short, targeted fix_instruction that \
the Script Generator can act on directly. Do not propose unrelated \
rewrites.\
"""


def _run_static_check(tsx_source: str) -> CompileResult:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".tsx", delete=False) as tmp:
        tmp.write(tsx_source)
        tmp_path = tmp.name

    try:
        proc = subprocess.run(
            ["node", os.path.abspath(_CHECKER_PATH), tmp_path],
            capture_output=True,
            encoding="utf-8",
            timeout=30,
        )
    finally:
        os.unlink(tmp_path)

    if proc.returncode not in (0,) or not proc.stdout.strip():
        return CompileResult(
            success=False,
            errors=[CompileErrorDetail(message=f"compiler_check.js failed to run: {proc.stderr.strip()[:500]}")],
            raw_stdout=proc.stdout,
            raw_stderr=proc.stderr,
        )

    payload = json.loads(proc.stdout)
    errors = [CompileErrorDetail(**e) for e in payload["errors"]]
    return CompileResult(success=payload["success"], errors=errors, raw_stdout=proc.stdout, raw_stderr=proc.stderr)


def compiler_fixer_node(state: PipelineState) -> dict:
    script = state["remotion_script"]
    compile_result = _run_static_check(script.tsx_source)

    if compile_result.success:
        return {"compile_result": compile_result}

    # --- failure path: diagnose + retrieve + produce a targeted fix instruction ---
    retry_count = state.get("retry_count", 0) + 1
    error_text = "; ".join(e.message for e in compile_result.errors)

    relevant_snippets = query_remotion_snippets(error_text, n_results=1)
    top_snippet = relevant_snippets[0] if relevant_snippets else None

    fix_plan = call_structured(
        "compiler_fixer_diagnosis",
        FixPlan,
        system_prompt=FIX_SYSTEM_PROMPT,
        mock_inputs={
            "compile_errors": [e.model_dump(mode="json") for e in compile_result.errors],
            "retrieved_snippet_id": top_snippet["id"] if top_snippet else None,
        },
        real_user_content=(
            f"Compile errors: {[e.model_dump_json() for e in compile_result.errors]}\n\n"
            f"Most relevant snippet: {top_snippet['document'] if top_snippet else 'none found'}"
        ),
    )

    return {
        "compile_result": compile_result,
        "retry_count": retry_count,
        "last_fix_instruction": fix_plan.fix_instruction,
    }
