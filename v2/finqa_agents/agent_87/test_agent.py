import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent


def _run(cmd):
    """Run *cmd* (a list) and raise if it exits with a non-zero status."""
    subprocess.run(cmd, check=True)


def main():
    """Run the reference solution, run the agent (offline), compare answers.

    If the caller provides the --output argument we will write the verdict
    ("1" for success, "0" for mismatch) to that file.  Otherwise we simply
    print the verdict to *stdout* – this is handy when developers invoke the
    script manually without having to remember the CLI syntax.
    """

    parser = argparse.ArgumentParser(
        description=(
            "Verify that the agent returns the same answer as the ground-truth "
            "plan script.  A verdict of 1 means success, 0 means failure."
        )
    )
    parser.add_argument(
        "--output",
        help="(optional) file that will receive the verdict; if omitted the verdict is printed to stdout",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Ensure we start from a clean, deterministic database.
    # ------------------------------------------------------------------
    _run(
        [
            sys.executable,
            str(THIS_DIR / "synthetic_db_generator_augmented.py"),
            "--output",
            "synthetic_finance.db",
        ]
    )

    # ------------------------------------------------------------------
    # 2) Obtain the reference answer via the canonical plan.
    # ------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmp:
        correct_path = Path(tmp) / "correct.txt"
        _run(
            [
                sys.executable,
                str(THIS_DIR / "correct_plan_augmented.py"),
                "--output",
                str(correct_path),
            ]
        )
        correct_answer = correct_path.read_text().strip()

        # --------------------------------------------------------------
        # 3) Run the *agent* in OFF-LINE deterministic mode (no API key).
        # --------------------------------------------------------------
        agent_out_path = Path(tmp) / "agent_answer.txt"
        verbose_path = Path(tmp) / "agent_verbose.json"

        _run(
            [
                sys.executable,
                str(THIS_DIR / "agent.py"),
                "--system_prompt_file",
                str(THIS_DIR / "agent_system_prompt.txt"),
                "--output",
                str(agent_out_path),
                "--output_verbose",
                str(verbose_path),
                # *No* --api_key argument: the agent will switch to its built-in
                # deterministic logic that must match the reference answer.
            ]
        )

        agent_answer = agent_out_path.read_text().strip()

    # ------------------------------------------------------------------
    # 4) Compare answers and decide verdict.
    # ------------------------------------------------------------------
    verdict = "1" if agent_answer == correct_answer else "0"

    if args.output:
        Path(args.output).write_text(verdict)
    else:
        # When invoked interactively we display the verdict so that developers
        # don’t *have* to provide the --output flag during quick iterations.
        print(verdict)


if __name__ == "__main__":
    main()
