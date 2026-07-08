import argparse
import subprocess
import sys
from pathlib import Path
import tempfile


def run_script(script: Path, output_path: Path, extra_args: list[str] | None = None):
    """Utility helper – execute *script* with a required ``--output`` argument
    (pointing to *output_path*) plus any *extra_args*.
    The function raises ``CalledProcessError`` if the child process fails.
    """
    cmd = [sys.executable, str(script), "--output", str(output_path)]
    if extra_args:
        cmd.extend(extra_args)
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compare the answer produced by agent.py with the ground-truth "
            "answer from correct_plan_augmented.py.  Emits ‘1’ on success, "
            "‘0’ on mismatch.  If --output is omitted the result is printed "
            "to stdout."
        )
    )
    parser.add_argument(
        "--output",
        required=False,
        help="Path to a file where the numeric result will be written.  If not provided, the result is printed.",
    )
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent

    # ------------------------------------------------------------------
    # 1️⃣  Obtain ground-truth answer via the canonical deterministic script
    # ------------------------------------------------------------------
    correct_script = base_dir / "correct_plan_augmented.py"
    with tempfile.TemporaryDirectory() as tmpdir:
        expected_path = Path(tmpdir) / "expected.txt"
        run_script(correct_script, expected_path)
        expected_answer = expected_path.read_text().strip()

    # ------------------------------------------------------------------
    # 2️⃣  Invoke the *agent* under test
    # ------------------------------------------------------------------
    agent_script = base_dir / "agent.py"
    system_prompt_file = base_dir / "agent_system_prompt.txt"
    with tempfile.TemporaryDirectory() as tmpdir:
        agent_answer_path = Path(tmpdir) / "agent.txt"
        verbose_path = Path(tmpdir) / "agent_verbose.json"

        extra = [
            "--system_prompt_file",
            str(system_prompt_file),
            "--model_name",
            "local-dummy",
            "--api_key",
            "none",
            "--api_base",
            "none",
            "--output_verbose",
            str(verbose_path),
        ]
        run_script(agent_script, agent_answer_path, extra_args=extra)
        agent_answer = agent_answer_path.read_text().strip()

    # ------------------------------------------------------------------
    # 3️⃣  Compare & emit/pass the result
    # ------------------------------------------------------------------
    result_str = "1" if agent_answer == expected_answer else "0"

    if args.output:
        Path(args.output).write_text(result_str)
    else:
        # No output path provided – fall back to stdout so that the harness
        # still receives a signal.
        print(result_str)


if __name__ == "__main__":
    main()
