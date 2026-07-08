import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

"""
-----------------------------------------------------------------------------
 Revised test_agent.py
-----------------------------------------------------------------------------
This version fixes two shortcomings observed in the previous iteration:

1. The harness that invokes *test_agent.py* might not supply the `--output`
   parameter.  The flag is now **optional** – if omitted, the script prints the
   result ("1" for pass, "0" for fail) to *stdout*.  If provided, the single
   character is also written to the designated file.

2. The ground-truth and agent programs both depend on a populated
   SQLite-database file called *synthetic_finance.db*.  We therefore invoke the
   **augmented** database-generator script up front to guarantee the database
   exists before running either program.
-----------------------------------------------------------------------------
"""

def run_subprocess(cmd, cwd):
    """Run *cmd* in *cwd*, raising on non-zero exit; returns completed process."""
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        # Surface stderr to aid debugging
        print("Command failed:", " ".join(cmd), file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        raise subprocess.CalledProcessError(result.returncode, cmd)
    return result


def main():
    parser = argparse.ArgumentParser(description="Evaluate the financial analysis agent.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM to use with agent.py")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL")
    parser.add_argument(
        "--output",
        help="File in which to write '1' (pass) or '0' (fail).  If omitted, the result is printed to stdout.",
        default=None,
    )
    args = parser.parse_args()

    project_root = Path(__file__).parent.resolve()

    # ------------------------------------------------------------------
    # Step-0: Ensure the SQLite database is present by running the
    #         augmented synthetic DB generator.
    # ------------------------------------------------------------------
    cmd_dbgen = [
        sys.executable,
        str(project_root / "synthetic_db_generator_augmented.py"),
        "--output",
        "synthetic_finance.db",
    ]
    run_subprocess(cmd_dbgen, cwd=project_root)

    # ------------------------------------------------------------------
    # Step-1: Obtain ground-truth answer via the canonical plan.
    # ------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        truth_path = tmpdir_path / "truth.txt"

        cmd_truth = [
            sys.executable,
            str(project_root / "correct_plan_augmented.py"),
            "--output",
            str(truth_path),
        ]
        run_subprocess(cmd_truth, cwd=project_root)
        expected_answer = truth_path.read_text(encoding="utf-8").strip()

        # --------------------------------------------------------------
        # Step-2: Invoke the agent under test.
        # --------------------------------------------------------------
        agent_ans_path = tmpdir_path / "agent_answer.txt"
        agent_verbose_path = tmpdir_path / "agent_verbose.json"
        system_prompt_file = project_root / "agent_system_prompt.txt"

        cmd_agent = [
            sys.executable,
            str(project_root / "agent.py"),
            "--system_prompt_file",
            str(system_prompt_file),
            "--output",
            str(agent_ans_path),
            "--output_verbose",
            str(agent_verbose_path),
            "--model_name",
            args.model_name,
        ]
        if args.api_key is not None:
            cmd_agent.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            cmd_agent.extend(["--api_base", args.api_base])

        run_subprocess(cmd_agent, cwd=project_root)
        agent_answer = agent_ans_path.read_text(encoding="utf-8").strip()

    # ------------------------------------------------------------------
    # Step-3: Compare answers.
    # ------------------------------------------------------------------
    final_result = "1" if agent_answer == expected_answer else "0"

    if args.output:
        Path(args.output).write_text(final_result, encoding="utf-8")
    else:
        print(final_result)


if __name__ == "__main__":
    main()
