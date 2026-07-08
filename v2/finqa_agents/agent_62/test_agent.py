import argparse
import subprocess
import sys
from pathlib import Path

###############################################################################
# Helper utilities
###############################################################################

def _run(cmd, cwd):
    """Run *cmd* (list of strings) inside *cwd*.

    If the subprocess exits with a non-zero status, raise ``RuntimeError`` that
    includes the captured STDOUT/STDERR to aid debugging.  Return STDOUT with
    trailing whitespace stripped.
    """
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(cmd)}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    return res.stdout.strip()

###############################################################################
# Main testing routine
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare the agent’s answer with the ground-truth answer produced by the reference plan."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the numeric result (1 = success, 0 = failure) will be written.",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent  # folder that contains all project files

    #######################################################################
    # 0. (Re)create the SQLite database so both the reference plan and the
    #    agent operate on a *fresh, identical* dataset.
    #######################################################################
    _run([sys.executable, "synthetic_db_generator_augmented.py", "--output", "synthetic_finance.db"], cwd=root)

    #######################################################################
    # 1. Obtain the *ground-truth* answer by running the reference plan.
    #######################################################################
    gt_path = root / "_expected_answer.txt"
    _run([sys.executable, "correct_plan_augmented.py", "--output", str(gt_path)], cwd=root)
    gt_answer = gt_path.read_text(encoding="utf-8").strip()

    #######################################################################
    # 2. Run the *agent* with the system prompt and capture its answer.
    #######################################################################
    agent_out_path = root / "_agent_answer.txt"
    verbose_path = root / "_agent_verbose.json"

    try:
        _run(
            [
                sys.executable,
                "agent.py",
                "--system_prompt_file",
                str(root / "agent_system_prompt.txt"),
                "--output",
                str(agent_out_path),
                "--output_verbose",
                str(verbose_path),
            ],
            cwd=root,
        )
    except Exception:
        # Any error in building or running the agent counts as an incorrect answer.
        Path(args.output).write_text("0", encoding="utf-8")
        return

    agent_answer = agent_out_path.read_text(encoding="utf-8").strip()

    #######################################################################
    # 3. Compare answers & record result.
    #######################################################################
    result = "1" if agent_answer == gt_answer else "0"
    Path(args.output).write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
