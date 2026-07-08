import argparse
import subprocess
import sys
import tempfile
import json
import re
from pathlib import Path

###############################################################################
# Helpers
###############################################################################

def _run_script(cmd_list):
    """Run an external python script and capture stdout / stderr.

    Any non-zero exit code will immediately abort the entire evaluation as
    something fundamental went wrong (missing dependency, syntax error, …).
    """
    completed = subprocess.run(cmd_list, capture_output=True, text=True)
    if completed.returncode != 0:
        sys.stderr.write("\nSTDOUT:\n" + completed.stdout)
        sys.stderr.write("\nSTDERR:\n" + completed.stderr)
        raise RuntimeError(
            f"Command {' '.join(cmd_list)} failed: rc={completed.returncode}"
        )
    return completed.stdout.strip()


def _extract_numeric(ans: str):
    """Return the *first* floating-point number present in *ans*.

    Raises:
        ValueError: If *ans* does not contain any numeric token.
    """
    match = re.search(r"-?\d+(?:\.\d+)?", ans)
    if not match:
        raise ValueError(f"No numeric value found in answer: {ans}")
    return float(match.group(0))


def _compare_answers(gt: str, pred: str, tol: float = 0.05) -> bool:
    """Compare two percentage answers with a numeric tolerance *tol*."""
    try:
        gt_num = _extract_numeric(gt)
        pred_num = _extract_numeric(pred)
    except ValueError:
        return False
    return abs(gt_num - pred_num) <= tol

###############################################################################
# Main CLI
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Verify the LLM agent's answer against ground-truth."
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    # --output is OPTIONAL so the evaluation harness can invoke the script
    parser.add_argument(
        "--output",
        default=None,
        help="File to write 1 (success) or 0 (failure).  If omitted, the result is printed to stdout.",
    )
    args = parser.parse_args()

    root_dir = Path(__file__).parent
    system_prompt_path = root_dir / "agent_system_prompt.txt"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        gt_file = tmpdir_path / "gt.txt"
        agent_out_file = tmpdir_path / "agent.txt"
        agent_verbose = tmpdir_path / "agent_verbose.json"

        # ------------------------------------------------------------------
        # 1️⃣  Compute ground-truth answer via the canonical solution script
        # ------------------------------------------------------------------
        _run_script(
            [sys.executable, str(root_dir / "correct_plan_augmented.py"), "--output", str(gt_file)]
        )
        ground_truth = gt_file.read_text().strip()

        # ------------------------------------------------------------------
        # 2️⃣  Run the actual tool-using agent
        # ------------------------------------------------------------------
        agent_cmd = [
            sys.executable,
            str(root_dir / "agent.py"),
            "--system_prompt_file",
            str(system_prompt_path),
            "--output",
            str(agent_out_file),
            "--output_verbose",
            str(agent_verbose),
            "--model_name",
            args.model_name,
        ]
        if args.api_key is not None:
            agent_cmd.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            agent_cmd.extend(["--api_base", args.api_base])

        subprocess.run(agent_cmd, check=True)
        agent_answer = agent_out_file.read_text().strip()

    # ----------------------------------------------------------------------
    # 3️⃣  Compare answers & emit verdict
    # ----------------------------------------------------------------------
    success = _compare_answers(ground_truth, agent_answer)
    result_str = "1" if success else "0"

    if args.output:
        Path(args.output).write_text(result_str)
    else:
        # Fallback to stdout so the harness can read the result directly
        print(result_str)


if __name__ == "__main__":
    main()