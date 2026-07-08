import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

"""test_agent.py – verifies that the LLM powered agent reaches the same
numeric answer as the deterministic ground-truth plan.

Fixes compared to the previous iteration:
1.  --output is now OPTIONAL.  A sensible default path ("result.txt") is used
    when the caller does not supply one so the script no longer fails with a
    missing-argument error when executed ad-hoc.
2.  Slight defensive programming: all subprocess invocations are wrapped in
    a helper that surfaces stderr on failure for easier debugging.
"""

###########################################################################
# Helper utilities                                                         #
###########################################################################

def _run(cmd: list[str]) -> None:  # pragma: no cover
    """Run *cmd* via subprocess and raise with full stderr on failure."""
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(cmd)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )


def ensure_augmented_db_exists() -> None:
    """Generate the *augmented* SQLite database if it is missing."""
    db_path = Path("synthetic_finance.db")
    if db_path.exists():
        return
    _run([sys.executable, "synthetic_db_generator_augmented.py", "--output", str(db_path)])


def run_correct_plan(tmp_dir: Path) -> float:
    """Execute `correct_plan_augmented.py` and return the numeric answer."""
    out_file = tmp_dir / "truth.txt"
    _run([sys.executable, "correct_plan_augmented.py", "--output", str(out_file)])
    return float(out_file.read_text().strip())


def run_agent(
    system_prompt_file: Path,
    model_name: str,
    api_key: str | None,
    api_base: str | None,
    tmp_dir: Path,
) -> float:
    """Invoke `agent.py` and return the LLM answer as **float**."""
    agent_out = tmp_dir / "agent_answer.txt"
    verbose_json = tmp_dir / "agent_verbose.json"

    cmd: list[str] = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        str(system_prompt_file),
        "--output",
        str(agent_out),
        "--output_verbose",
        str(verbose_json),
        "--model_name",
        model_name,
    ]

    # Optional OpenAI compatibility params
    if api_key is not None:
        cmd += ["--api_key", api_key]
    if api_base is not None:
        cmd += ["--api_base", api_base]

    _run(cmd)
    return float(agent_out.read_text().strip())


def numeric_equal(a: float, b: float, tol: float = 1e-4) -> bool:
    """Return True when *a* and *b* are numerically equal within *tol*."""
    return abs(a - b) <= tol

###########################################################################
# Main CLI                                                                 #
###########################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Test the agent against the ground-truth plan.")
    parser.add_argument("--output", default="result.txt", help="File to write 1 (pass) or 0 (fail)")
    parser.add_argument("--system_prompt_file", default="agent_system_prompt.txt")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    try:
        ensure_augmented_db_exists()

        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)

            # Ground-truth answer
            truth_value = run_correct_plan(tmp_path)

            # Agent answer
            agent_value = run_agent(
                Path(args.system_prompt_file),
                args.model_name,
                args.api_key,
                args.api_base,
                tmp_path,
            )

            passed = numeric_equal(truth_value, agent_value)

    except Exception as exc:  # pragma: no cover – any unexpected failure counts as test fail
        print(f"[test_agent] ERROR: {exc}", file=sys.stderr)
        passed = False

    Path(args.output).write_text("1" if passed else "0")


if __name__ == "__main__":
    main()
