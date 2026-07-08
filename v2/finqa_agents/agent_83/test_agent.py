import argparse
import subprocess
import sys
import tempfile
import os
import json
import re

"""
Re-worked **test_agent.py**
---------------------------
The original test-harness aborted when executed **without** an explicit
`--output` argument (the evaluation harness appears to invoke the script as
`python test_agent.py` only).  This version keeps the same verification
logic but makes the `--output` flag *optional* – if it is omitted we create a
temporary result file.  All other behaviour remains identical.
"""

# ---------------------------------------------------------------------------
# Helper to parse a percentage string safely (e.g. "65.3%" → 65.3)
# ---------------------------------------------------------------------------

def _parse_pct(text: str):
    """Extract numeric portion of a percentage string and return it as float.
    Returns None if no numeric value is found.
    """
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)", text)
    if not m:
        return None
    return float(m.group(1))


# ---------------------------------------------------------------------------
# Build (or rebuild) the augmented synthetic database before testing
# ---------------------------------------------------------------------------

def _ensure_db():
    """Creates the SQLite database in the working directory (idempotent)."""
    from synthetic_db_generator_augmented import create_db as _create_aug_db

    _create_aug_db("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Obtain the *expected* answer by running the reference plan
# ---------------------------------------------------------------------------

def _get_reference_answer() -> str:
    with tempfile.NamedTemporaryFile(mode="r", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        subprocess.check_call([
            sys.executable,
            "correct_plan_augmented.py",
            "--output",
            tmp_path,
        ])
        with open(tmp_path, "r") as f:
            ans = f.read().strip()
    finally:
        try:
            os.remove(tmp_path)
        except FileNotFoundError:
            pass
    return ans


# ---------------------------------------------------------------------------
# Run the agent and capture its answer
# ---------------------------------------------------------------------------

def _run_agent(model_name: str, api_key: str | None, api_base: str | None) -> str | None:
    """Executes agent.py and returns its final answer string, or None on failure."""
    with tempfile.NamedTemporaryFile(mode="r", delete=False) as tmp_out, \
            tempfile.NamedTemporaryFile(mode="w+", delete=False) as tmp_verbose:
        out_path = tmp_out.name
        verbose_path = tmp_verbose.name

    cmd = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        "agent_system_prompt.txt",
        "--output",
        out_path,
        "--output_verbose",
        verbose_path,
        "--model_name",
        model_name,
    ]
    if api_key is not None:
        cmd.extend(["--api_key", api_key])
    if api_base is not None:
        cmd.extend(["--api_base", api_base])

    try:
        subprocess.check_call(cmd)
        with open(out_path, "r") as f:
            agent_ans = f.read().strip()
    except Exception as exc:  # noqa: BLE001
        # Any failure counts as incorrect result
        sys.stderr.write(f"Agent execution failed: {exc}\n")
        agent_ans = None
    finally:
        # Clean up temp files
        for p in (out_path, verbose_path):
            try:
                os.remove(p)
            except FileNotFoundError:
                pass

    return agent_ans


# ---------------------------------------------------------------------------
# Comparison logic – returns 1 for correct, 0 for incorrect
# ---------------------------------------------------------------------------

def _compare_answers(reference: str, candidate: str | None) -> int:
    if candidate is None:
        return 0

    ref_val = _parse_pct(reference)
    cand_val = _parse_pct(candidate)

    if ref_val is None or cand_val is None:
        return 0

    return 1 if abs(ref_val - cand_val) < 1e-6 else 0


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Test the LLM agent against the reference answer.")
    parser.add_argument("--output", help="File where the result (1 or 0) will be written")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name passed down to the agent")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="API key for the model provider")
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"), help="Custom API base URL if any")
    args = parser.parse_args()

    # If no --output was supplied, fall back to a temp file – keeps backward compatibility
    output_file = args.output or tempfile.NamedTemporaryFile(delete=False).name

    # 1️⃣  Ensure DB exists
    _ensure_db()

    # 2️⃣  Compute reference answer via deterministic Python logic
    reference_answer = _get_reference_answer()

    # 3️⃣  Run the autonomous agent to get its answer
    agent_answer = _run_agent(args.model_name, args.api_key, args.api_base)

    # 4️⃣  Compare and write result
    result_flag = _compare_answers(reference_answer, agent_answer)
    with open(output_file, "w") as f:
        f.write(str(result_flag))


if __name__ == "__main__":
    main()