import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

###############################################################################
# Helper utilities                                                            #
###############################################################################

def _ensure_database() -> None:
    """(Re)create the augmented synthetic DB so the test is self-contained."""
    subprocess.run(
        [sys.executable, "synthetic_db_generator_augmented.py", "--output", "synthetic_finance.db"],
        check=True,
        capture_output=True,
    )


def _run_correct_plan(dest: Path) -> None:
    """Execute correct_plan_augmented.py and store its answer in *dest*."""
    subprocess.run(
        [sys.executable, "correct_plan_augmented.py", "--output", str(dest)],
        check=True,
        capture_output=True,
    )


def _run_agent(
    system_prompt_path: Path,
    answer_path: Path,
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> None:
    """Invoke agent.py and save its plain answer to *answer_path*."""

    verbose_path = answer_path.with_suffix(".verbose.json")

    cmd = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        str(system_prompt_path),
        "--output",
        str(answer_path),
        "--output_verbose",
        str(verbose_path),
    ]

    # The following CLI parameters are optional – include only if supplied
    if model_name:
        cmd.extend(["--model_name", model_name])
    if api_key:
        cmd.extend(["--api_key", api_key])
    if api_base:
        cmd.extend(["--api_base", api_base])

    subprocess.run(cmd, check=True)


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – simple wrapper
    parser = argparse.ArgumentParser(
        description="Evaluate the agent's answer against ground-truth using the augmented environment."
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat model identifier (e.g. gpt-3.5-turbo-0613). Defaults to this value if omitted.",
    )
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (optional)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="Destination file where 1 or 0 will be written")
    args = parser.parse_args()

    # 1️⃣  Ensure the database exists
    _ensure_database()

    # 2️⃣  Obtain the correct answer via the reference plan
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        gt_file = tmp_path / "ground_truth.txt"
        _run_correct_plan(gt_file)
        ground_truth = gt_file.read_text(encoding="utf-8").strip()

        # 3️⃣  Run the agent under test
        agent_file = tmp_path / "agent_answer.txt"
        _run_agent(Path("agent_system_prompt.txt"), agent_file, args.model_name, args.api_key, args.api_base)
        agent_answer = agent_file.read_text(encoding="utf-8").strip()

    # 4️⃣  Compare answers (exact match after stripping whitespace)
    success = int(agent_answer == ground_truth)

    Path(args.output).write_text(str(success), encoding="utf-8")


if __name__ == "__main__":
    main()
