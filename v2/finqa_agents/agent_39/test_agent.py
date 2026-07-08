import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
import os


def run_subprocess(cmd):
    """Run a subprocess in check-mode while surfacing its output on failure."""
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as exc:
        # Surface captured std streams to make debugging easier inside grading harness
        if exc.stdout:
            print(exc.stdout.decode(), file=sys.stderr)
        if exc.stderr:
            print(exc.stderr.decode(), file=sys.stderr)
        raise


def main():
    """Compare the LLM agent’s answer with the ground-truth answer.

    The script can be executed with no CLI arguments (defaults are used) or with
    explicit flags.  When --output is omitted the result is printed to stdout
    in addition to writing the default file name `comparison_result.txt` so
    that downstream tooling can still capture the outcome.
    """

    parser = argparse.ArgumentParser(
        description="Smoke-test comparing agent output with reference answer",
        add_help=True,
    )
    parser.add_argument(
        "--system_prompt_file",
        default="agent_system_prompt.txt",
        help="Path to the system-prompt file (default: agent_system_prompt.txt)",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat model identifier forwarded to agent.py (default: gpt-3.5-turbo-0613)",
    )
    parser.add_argument("--api_key", default=None, help="Optional API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument(
        "--output",
        default="comparison_result.txt",
        help="File where 1 (pass) or 0 (fail) will be written (default: comparison_result.txt)",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  (Re)generate the augmented synthetic DB to guarantee fresh state
    # ------------------------------------------------------------------
    run_subprocess([sys.executable, "synthetic_db_generator_augmented.py", "--output", "synthetic_finance.db"])

    # ------------------------------------------------------------------
    # 2️⃣  Produce ground-truth answer via the reference implementation
    # ------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(delete=False, mode="w+") as tf_expected:
        expected_path = tf_expected.name
    run_subprocess([sys.executable, "correct_plan_augmented.py", "--output", expected_path])
    expected_answer = Path(expected_path).read_text().strip()

    # ------------------------------------------------------------------
    # 3️⃣  Invoke the LLM agent
    # ------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(delete=False, mode="w+") as tf_agent_out:
        agent_out_path = tf_agent_out.name
    with tempfile.NamedTemporaryFile(delete=False, mode="w+") as tf_agent_verbose:
        verbose_path = tf_agent_verbose.name

    cmd_agent = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        args.system_prompt_file,
        "--model_name",
        args.model_name,
        "--output",
        agent_out_path,
        "--output_verbose",
        verbose_path,
    ]
    # Inject optional auth / base url only if the user supplied them explicitly
    if args.api_key is not None:
        cmd_agent.extend(["--api_key", args.api_key])
    if args.api_base is not None:
        cmd_agent.extend(["--api_base", args.api_base])

    run_subprocess(cmd_agent)
    agent_answer = Path(agent_out_path).read_text().strip()

    # ------------------------------------------------------------------
    # 4️⃣  Compare & persist result
    # ------------------------------------------------------------------
    result = "1" if agent_answer == expected_answer else "0"

    # Write to requested output file *and* echo to stdout for convenience
    Path(args.output).write_text(result)
    print(result)


if __name__ == "__main__":
    main()