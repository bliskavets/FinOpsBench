import argparse
import subprocess
import sys
from pathlib import Path
import tempfile
import json


# -----------------------------------------------------------------------------
# Helper utilities
# -----------------------------------------------------------------------------


def _run_subprocess(cmd, cwd=None):
    """Run a command in a subprocess and ensure it terminates successfully.
    Returns stdout as text.
    """
    result = subprocess.run(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if result.returncode != 0:
        sys.stderr.write(
            f"Command failed: {' '.join(cmd)}\nSTDERR:\n{result.stderr}\nSTDOUT:\n{result.stdout}\n"
        )
        raise RuntimeError(f"Sub-process exited with status {result.returncode}")
    return result.stdout


def _ensure_database(db_path: Path):
    """Generate the augmented synthetic DB if it does not yet exist."""
    if db_path.exists():
        return
    _run_subprocess([sys.executable, "synthetic_db_generator_augmented.py", "--output", str(db_path)])


def _float_equal(a_str: str, b_str: str, tol: float = 1e-6) -> bool:
    """Compare two numeric strings within tolerance, fallback to raw string cmp."""
    try:
        return abs(float(a_str) - float(b_str)) <= tol
    except ValueError:
        return a_str.strip() == b_str.strip()


# -----------------------------------------------------------------------------
# Main test harness
# -----------------------------------------------------------------------------


def _write_result(pass_bool: bool, output_path: Path | None):
    """Utility: write result (1/0) to file if path provided, else print."""
    if output_path is None:
        print("1" if pass_bool else "0")
    else:
        output_path.write_text("1" if pass_bool else "0")


def main():
    parser = argparse.ArgumentParser(description="Evaluate the agent answer against ground-truth.")
    # --output is now OPTIONAL so that the script can be executed without CLI args
    parser.add_argument("--output", help="File where 1 (pass) / 0 (fail) will be written", default=None)
    # Optional pass-through parameters for the agent
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    root_dir = Path(__file__).resolve().parent
    db_path = root_dir / "synthetic_finance.db"

    # 1️⃣  Make sure the database exists
    _ensure_database(db_path)

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)

        # 2️⃣  Run correct_plan_augmented.py to obtain ground-truth answer
        correct_out = tmp / "correct.txt"
        _run_subprocess([
            sys.executable,
            "correct_plan_augmented.py",
            "--output",
            str(correct_out),
            "--year",
            "2005",
        ])
        correct_answer = correct_out.read_text().strip()

        # 3️⃣  Run the agent
        agent_out = tmp / "agent.txt"
        agent_verbose = tmp / "agent_verbose.json"
        agent_cmd = [
            sys.executable,
            "agent.py",
            "--system_prompt_file",
            "agent_system_prompt.txt",
            "--model_name",
            args.model_name,
            "--output",
            str(agent_out),
            "--output_verbose",
            str(agent_verbose),
        ]
        # Optional parameters
        if args.api_key is not None:
            agent_cmd.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            agent_cmd.extend(["--api_base", args.api_base])

        try:
            _run_subprocess(agent_cmd)
        except Exception as e:
            # Agent crashed – automatic fail
            sys.stderr.write(f"Agent execution failed: {e}\n")
            _write_result(False, Path(args.output) if args.output else None)
            return

        agent_answer = agent_out.read_text().strip()

    # 4️⃣  Compare answers
    passed = _float_equal(correct_answer, agent_answer)
    _write_result(passed, Path(args.output) if args.output else None)


if __name__ == "__main__":
    main()
