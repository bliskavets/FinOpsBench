import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

# Ensure the augmented DB & reference answer exist via the deterministic script
from correct_plan_augmented import main as correct_main  # noqa: E402


###############################################################################
# Helper functions                                                            #
###############################################################################

def run_correct_plan() -> str:
    """Execute `correct_plan_augmented.main` programmatically and return answer
    as a *string*.
    """
    with tempfile.NamedTemporaryFile(mode="r+") as tmp:
        correct_main(tmp.name)
        tmp.seek(0)
        return tmp.read().strip()


def run_agent(system_prompt_file: str) -> str:
    """Invoke `agent.py` as a subprocess, capture its answer and return it.

    The agent's stdout is *not* used – we rely on the `--output` file specified
    on the CLI.
    """
    # Create temporary files that the subprocess will populate
    agent_output_file = tempfile.NamedTemporaryFile(delete=False)
    verbose_output_file = tempfile.NamedTemporaryFile(delete=False)
    agent_output_file.close()
    verbose_output_file.close()

    cmd = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        system_prompt_file,
        "--output",
        agent_output_file.name,
        "--output_verbose",
        verbose_output_file.name,
        # No API credentials supplied by default; the agent has an offline path
    ]

    subprocess.run(cmd, check=True)

    # Read the answer produced by the agent
    answer = Path(agent_output_file.name).read_text().strip()

    # Cleanup (retain verbose for potential manual inspection)
    Path(agent_output_file.name).unlink(missing_ok=True)

    return answer


###############################################################################
# Main script                                                                 #
###############################################################################

def main() -> None:  # noqa: D401
    """Compare the agent's answer to the ground-truth and emit 1/0."""

    parser = argparse.ArgumentParser(
        description="Test the agent's answer against the reference solution."
    )
    parser.add_argument(
        "--output",
        default="test_result.txt",
        help="File where 1 (pass) or 0 (fail) will be written.  Defaults to 'test_result.txt'.",
    )
    args = parser.parse_args()

    try:
        correct_answer = run_correct_plan()
        agent_answer = run_agent("agent_system_prompt.txt")
        result_flag = "1" if agent_answer == correct_answer else "0"
    except Exception as exc:
        # Treat any exception as a failure; emit diagnostics to stderr
        sys.stderr.write(f"[test_agent] Error during evaluation: {exc}\n")
        result_flag = "0"

    Path(args.output).write_text(result_flag)


if __name__ == "__main__":
    main()
