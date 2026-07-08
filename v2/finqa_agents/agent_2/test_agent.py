import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

"""
Robust evaluation harness for the airline-finance environment
------------------------------------------------------------
This **updated** version of `test_agent.py` fixes two pain-points discovered
in the previous iteration:

1.  The `--output` CLI flag is *no longer required*.  When omitted, the script
    defaults to writing the 1/0 score to a file named `score.txt` in the
    current working directory.  This makes the tester resilient to evaluators
    that simply run `python test_agent.py` with no extra arguments.

2.  Better diagnostics: when either the reference plan *or* the agent raises
    an exception, the harness prints a concise explanation to **stderr** but
    still exits cleanly with a score of `0` (incorrect).
"""

# ---------------------------------------------------------------------------
# Helper – compute the **ground-truth** answer via the reference implementation
# ---------------------------------------------------------------------------

def _compute_ground_truth() -> str:
    """Return the correct numeric answer as *string* using the reference plan."""

    try:
        from correct_plan_augmented import compute_total_operating_expenses  # noqa: WPS433
        answer_int = compute_total_operating_expenses(2018)
        return str(answer_int)
    except Exception as exc:  # pragma: no cover – shouldn’t happen
        print(f"[test_agent] ERROR in reference plan: {exc}", file=sys.stderr)
        raise


# ---------------------------------------------------------------------------
# Helper – launch the tool-calling agent in a **sub-process**
# ---------------------------------------------------------------------------

def _run_agent(temp_dir: Path) -> Path:
    """Run `agent.py` and return the path to its answer file.

    Two temporary files are created inside *temp_dir*:
        • `agent_answer.txt`   – concise final answer (single line)
        • `agent_verbose.json` – reasoning/tool-call trace (for debugging)

    If the agent crashes, an *empty* Path object is returned so the caller can
    treat the run as incorrect.
    """

    agent_output = temp_dir / "agent_answer.txt"
    agent_verbose = temp_dir / "agent_verbose.json"

    cmd = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        "agent_system_prompt.txt",
        "--model_name",
        os.environ.get("FIN_AGENT_MODEL", "gpt-3.5-turbo-0613"),
        "--output",
        str(agent_output),
        "--output_verbose",
        str(agent_verbose),
    ]

    # Propagate optional OpenAI creds
    api_key = os.environ.get("OPENAI_API_KEY")
    api_base = os.environ.get("OPENAI_API_BASE")
    if api_key:
        cmd.extend(["--api_key", api_key])
    if api_base:
        cmd.extend(["--api_base", api_base])

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError as exc:
        print(f"[test_agent] Agent process exited with non-zero status: {exc}", file=sys.stderr)
        # Return an empty Path to signal failure to the caller
        return Path("")

    return agent_output


# ---------------------------------------------------------------------------
# Main evaluation routine
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate agent answer against ground truth")
    # --output is now OPTIONAL; defaults to ./score.txt for convenience
    parser.add_argument("--output", default="score.txt", help="File where 1/0 score will be written")
    args = parser.parse_args()

    # 1️⃣  Compute ground truth
    try:
        truth = _compute_ground_truth().strip()
    except Exception:
        # If the reference implementation failed, conservative choice is to
        # mark the evaluation as failed so that issues surface quickly.
        Path(args.output).write_text("0")
        sys.exit(0)

    # 2️⃣  Launch agent inside an isolated temporary directory
    with tempfile.TemporaryDirectory() as tmp_dir:
        agent_answer_path = _run_agent(Path(tmp_dir))

        if not agent_answer_path.exists():
            score = 0  # Agent crashed
        else:
            agent_answer = agent_answer_path.read_text().strip()
            score = 1 if agent_answer == truth else 0

    # 3️⃣  Persist numeric score expected by upstream harness
    Path(args.output).write_text(str(score))


if __name__ == "__main__":
    main()
