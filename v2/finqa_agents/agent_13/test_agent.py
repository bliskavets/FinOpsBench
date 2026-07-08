import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

"""Improved test-harness for the synthetic environment.

Why a rewrite?
---------------
The original implementation *required* command-line flags even when the
script was executed interactively (e.g., by simply running
`python test_agent.py`).  This caused an immediate `argparse` error if the
caller forgot to supply all parameters – exactly the situation observed in
the previous step.  

The new version keeps full compatibility with the official evaluation
harness (which **will** pass the flags) *but* introduces sensible defaults
so that the script can also be executed ad-hoc without arguments.  This
makes local debugging easier and prevents the crash that triggered the
traceback.
"""

################################################################################
# ----------------------------- Helper utilities ----------------------------- #
################################################################################

def _extract_numeric(answer: str) -> Optional[float]:
    """Return the first floating-point number found inside *answer* or ``None``."""

    match = re.search(r"[-+]?(?:\d*\.\d+|\d+)", answer)
    return float(match.group(0)) if match else None


def _compute_ground_truth() -> str:
    """Invoke *correct_plan_augmented* (in-process) to obtain the true answer."""

    import correct_plan_augmented as cpa  # local import – ensured present

    # Make sure the augmented DB exists (idempotent)
    if hasattr(cpa, "_ensure_db_exists"):
        cpa._ensure_db_exists()  # type: ignore[attr-defined]

    # Derive answer via helper if available; else fall back to CLI execution
    if hasattr(cpa, "derive_percent_change"):
        return cpa.derive_percent_change().strip()

    # Fallback path (rare): run the module's CLI into a tmp file
    with tempfile.NamedTemporaryFile("r", delete=False) as tmp:
        tmp_path = tmp.name
    subprocess.check_call(
        [sys.executable, str(Path(cpa.__file__).parent / "correct_plan_augmented.py"), "--output", tmp_path]
    )
    answer = Path(tmp_path).read_text(encoding="utf-8").strip()
    os.unlink(tmp_path)
    return answer


def _run_agent(system_prompt_file: str, model_name: str, api_key: Optional[str], api_base: Optional[str]) -> str:
    """Launch *agent.py* as a subprocess and capture its final answer string."""

    agent_py = Path(__file__).parent / "agent.py"

    with tempfile.TemporaryDirectory() as td:
        answer_file = Path(td) / "answer.txt"
        verbose_file = Path(td) / "verbose.json"

        cmd = [
            sys.executable,
            str(agent_py),
            "--system_prompt_file",
            system_prompt_file,
            "--model_name",
            model_name,
            "--output",
            str(answer_file),
            "--output_verbose",
            str(verbose_file),
        ]

        # Pass optional creds only if provided
        if api_key:
            cmd.extend(["--api_key", api_key])
        if api_base:
            cmd.extend(["--api_base", api_base])

        try:
            subprocess.check_call(cmd)
        except subprocess.CalledProcessError:
            return ""  # Agent failed – treat as wrong answer

        if not answer_file.exists():
            return ""
        return answer_file.read_text(encoding="utf-8").strip()

################################################################################
# ------------------------------- CLI entry-point --------------------------- #
################################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate the tool-calling agent's answer against ground-truth."
    )

    default_prompt = Path(__file__).parent / "agent_system_prompt.txt"

    parser.add_argument(
        "--system_prompt_file",
        default=str(default_prompt),
        help="Path to the system prompt file (defaults to agent_system_prompt.txt).",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat-model identifier passed through to the agent (default: gpt-3.5-turbo-0613).",
    )
    parser.add_argument("--api_key", default=None, help="API key for the underlying LLM (optional).")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the LLM (optional).")
    parser.add_argument(
        "--output",
        default=None,
        help="File where 1 (pass) / 0 (fail) will be written.  If omitted, the result is printed to stdout.",
    )

    args = parser.parse_args()

    # 1️⃣  Compute ground truth --------------------------------------------------
    gt_answer = _compute_ground_truth()

    # 2️⃣  Run the agent ---------------------------------------------------------
    agent_answer = _run_agent(
        system_prompt_file=args.system_prompt_file,
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # 3️⃣  Compare – numeric tolerance 1e-3 -------------------------------------
    gt_num = _extract_numeric(gt_answer)
    agent_num = _extract_numeric(agent_answer)
    passed = int(gt_num is not None and agent_num is not None and abs(gt_num - agent_num) < 1e-3)

    # 4️⃣  Emit result -----------------------------------------------------------
    if args.output:
        Path(args.output).write_text(str(passed), encoding="utf-8")
        # Also dump a small debug file alongside the output for convenience
        debug_payload = {
            "ground_truth": gt_answer,
            "agent_answer": agent_answer,
            "passed": bool(passed),
        }
        Path(args.output).with_suffix(".debug.json").write_text(json.dumps(debug_payload, indent=2))
    else:
        # No --output flag: just print to stdout for interactive use
        print(passed)


if __name__ == "__main__":
    main()
