import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

"""test_agent.py – self-check harness
====================================
This script runs **both** the reference implementation (correct_plan_augmented.py)
and the agent (agent.py working in deterministic *mock-model* mode) then
compares the two answers.  It exits by writing *1* (success) or *0* (failure)
to the path supplied by `--output` **or** prints the digit to *stdout* if the
flag is omitted.  Making the `--output` flag optional prevents crashes when the
script is invoked without arguments during ad-hoc interactive runs.
"""

def _run_correct_plan(expected_file: Path) -> None:
    """Execute correct_plan_augmented.py and write its answer to *expected_file*."""
    script = Path(__file__).with_name("correct_plan_augmented.py")
    subprocess.check_call([sys.executable, str(script), "--output", str(expected_file)])


def _run_agent(agent_out: Path, verbose_out: Path, system_prompt: Path) -> None:
    """Run agent.py in deterministic mode so no API key is required."""
    agent_script = Path(__file__).with_name("agent.py")
    subprocess.check_call(
        [
            sys.executable,
            str(agent_script),
            "--system_prompt_file",
            str(system_prompt),
            "--model_name",
            "mock-model",  # triggers the deterministic branch inside agent.py
            "--output",
            str(agent_out),
            "--output_verbose",
            str(verbose_out),
        ]
    )


def compare_answers(expected: str, got: str) -> int:
    """Return **1** if *expected* equals *got* after stripping; otherwise **0**."""
    return int(expected.strip() == got.strip())


def main() -> None:  # pragma: no cover – CLI entry-point
    parser = argparse.ArgumentParser(
        description="Validate the agent's answer against the reference solution."
    )
    parser.add_argument(
        "--output",
        help="File where 1 (success) or 0 (failure) will be written.  If omitted, result is printed to stdout.",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    system_prompt_file = root / "agent_system_prompt.txt"

    with tempfile.TemporaryDirectory() as tmpdir_str:
        tmpdir = Path(tmpdir_str)
        expected_file = tmpdir / "expected.txt"
        agent_file = tmpdir / "agent.txt"
        verbose_file = tmpdir / "verbose.json"

        # 1️⃣  Reference answer
        _run_correct_plan(expected_file)
        expected_answer = expected_file.read_text(encoding="utf-8")

        # 2️⃣  Agent answer
        _run_agent(agent_file, verbose_file, system_prompt_file)
        agent_answer = agent_file.read_text(encoding="utf-8")

        # 3️⃣  Compare
        result = compare_answers(expected_answer, agent_answer)

    if args.output:
        Path(args.output).write_text(str(result), encoding="utf-8")
    else:
        # Fallback – print to stdout so a human sees something useful.
        print(result)


if __name__ == "__main__":
    main()
