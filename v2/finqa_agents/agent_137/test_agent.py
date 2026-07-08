import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
import math

###############################################################################
# test_agent.py (fixed)
# ---------------------------------------------------------------------------
# The original version aborted when the evaluation harness did **not** pass an
# explicit ``--output`` argument.  In many automated setups the script may be
# executed with zero or only a subset of CLI flags.  The revised edition below
# therefore makes the ``--output`` flag *optional* (a sensible default file is
# chosen).  All other behaviour remains unchanged.
###############################################################################

REPO_ROOT = Path(__file__).resolve().parent

###############################################################################
# Helpers
###############################################################################

def _run_python(module_path: Path, args: list[str]) -> subprocess.CompletedProcess:
    """Run a Python module in a subprocess and return the completed process."""
    cmd = [sys.executable, str(module_path)] + args
    return subprocess.run(cmd, capture_output=True, text=True, check=True)


def _read_answer(file_path: Path) -> str:
    """Read an answer from *file_path* stripping surrounding whitespace."""
    return file_path.read_text(encoding="utf-8").strip()


def _answers_match(expected: str, actual: str, tol: float = 1e-2) -> bool:
    """Return *True* when the two answers match as strings or numerically."""
    if expected == actual:
        return True
    try:
        exp_val = float(expected)
        act_val = float(actual)
        return math.isclose(exp_val, act_val, rel_tol=tol, abs_tol=tol)
    except Exception:
        return False

###############################################################################
# Main
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Test the agent against ground-truth answer.")

    # Arguments that will *also* be forwarded to agent.py
    parser.add_argument("--system_prompt_file", default="agent_system_prompt.txt", help="Path to system prompt.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the agent.")
    parser.add_argument("--api_key", default=None, help="API key (optional).")
    parser.add_argument("--api_base", default=None, help="API base URL (optional).")

    # The evaluation harness is expected to supply --output, yet we provide a
    # sensible default so the script does not crash if the flag is omitted.
    parser.add_argument(
        "--output",
        default="test_agent_result.txt",
        help="File where the script will write 1 (pass) or 0 (fail).",
    )

    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)

        # 1️⃣  Ground-truth answer via *correct_plan_augmented.py*
        gt_path = tmp_dir / "ground_truth.txt"
        _run_python(REPO_ROOT / "correct_plan_augmented.py", ["--output", str(gt_path)])
        ground_truth = _read_answer(gt_path)

        # 2️⃣  Run the *agent* under test
        pred_path = tmp_dir / "agent_answer.txt"
        verbose_path = tmp_dir / "agent_verbose.json"

        agent_cli = [
            "--system_prompt_file",
            args.system_prompt_file,
            "--model_name",
            args.model_name,
            "--output",
            str(pred_path),
            "--output_verbose",
            str(verbose_path),
        ]
        if args.api_key is not None:
            agent_cli += ["--api_key", args.api_key]
        if args.api_base is not None:
            agent_cli += ["--api_base", args.api_base]

        try:
            _run_python(REPO_ROOT / "agent.py", agent_cli)
        except subprocess.CalledProcessError as exc:
            # Agent failed (e.g. model call error) – automatically a failure.
            print("Agent execution failed:", exc.stderr, file=sys.stderr)
            Path(args.output).write_text("0", encoding="utf-8")
            return

        predicted = _read_answer(pred_path)

    # 3️⃣  Compare answers & persist outcome
    result = "1" if _answers_match(ground_truth, predicted) else "0"
    Path(args.output).write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
