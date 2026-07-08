import argparse
import subprocess
import sys
from pathlib import Path
import tempfile
import json
import os

"""
 test_agent.py (fixed)
 --------------------
Runs the deterministic reference solution (``correct_plan_augmented.py``) and
then the LLM-powered agent (``agent.py``).  It compares the two outputs and
writes "1" to --output if they match exactly (after stripping whitespace), or
"0" otherwise.

The previous version raised a *SyntaxError* because the ``with`` statement that
opened two temporary files was split across two lines without a line-continuation
character or parentheses.  This revision opens the two temporary files in
separate, easy-to-read blocks.
"""

PROJECT_ROOT = Path(__file__).resolve().parent


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def run_python_module(module_path: Path, args: list[str]) -> subprocess.CompletedProcess:
    """Execute ``python module_path ...`` and capture (stdout, stderr)."""
    cmd = [sys.executable, str(module_path), *args]
    return subprocess.run(cmd, capture_output=True, text=True)


def safe_read_txt(file_path: Path) -> str:
    """Read *file_path* if it exists, else return the empty string."""
    try:
        return file_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate the agent’s answer versus the reference solution."
    )
    parser.add_argument("--output", required=True, help="Path to write 1 (pass) or 0 (fail)")
    # Accept arbitrary extra CLI switches so the evaluation harness can pass
    # through model credentials / custom parameters without breaking the script.
    parser.add_argument("extras", nargs=argparse.REMAINDER)
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Run the reference solution and capture its answer
    # ---------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(delete=False, suffix="_ref.txt") as tmp_ref:
        ref_path = Path(tmp_ref.name)

    ref_proc = run_python_module(
        PROJECT_ROOT / "correct_plan_augmented.py",
        ["--output", str(ref_path)],
    )

    # The reference solution should *never* fail; if it does, treat as failure.
    if ref_proc.returncode != 0:
        Path(args.output).write_text("0", encoding="utf-8")
        sys.exit(0)

    reference_answer = safe_read_txt(ref_path).strip()

    # ---------------------------------------------------------------------
    # 2. Run the agent and capture its answer
    # ---------------------------------------------------------------------
    tmp_agent = tempfile.NamedTemporaryFile(delete=False, suffix="_agent.txt")
    agent_out_path = Path(tmp_agent.name)
    tmp_agent.close()

    tmp_verbose = tempfile.NamedTemporaryFile(delete=False, suffix="_agent_verbose.json")
    agent_verbose_path = Path(tmp_verbose.name)
    tmp_verbose.close()

    agent_proc = run_python_module(
        PROJECT_ROOT / "agent.py",
        [
            "--system_prompt_file",
            str(PROJECT_ROOT / "agent_system_prompt.txt"),
            "--output",
            str(agent_out_path),
            "--output_verbose",
            str(agent_verbose_path),
            # Forward common environment variables if provided (they may be
            # optional; we do not enforce their presence).
            "--model_name",
            os.getenv("MODEL_NAME", "gpt-3.5-turbo-0613"),
            "--api_key",
            os.getenv("OPENAI_API_KEY", ""),
            "--api_base",
            os.getenv("OPENAI_API_BASE", ""),
        ],
    )

    # If the agent execution errors, the test fails.
    if agent_proc.returncode != 0:
        Path(args.output).write_text("0", encoding="utf-8")
        sys.exit(0)

    agent_answer = safe_read_txt(agent_out_path).strip()

    # ---------------------------------------------------------------------
    # 3. Compare answers and write result
    # ---------------------------------------------------------------------
    result = "1" if agent_answer == reference_answer else "0"
    Path(args.output).write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
