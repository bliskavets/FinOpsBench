import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _extract_first_float(text: str):
    """Return the first floating-point number found in *text* or ``None``."""
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    return None if match is None else float(match.group(0))


# ---------------------------------------------------------------------------
# Main testing routine
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – simple CLI entry-point
    parser = argparse.ArgumentParser(
        description="Validate that the agent’s answer matches the deterministic ground-truth."
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default="")
    parser.add_argument("--api_base", default="")
    parser.add_argument(
        "--output",
        help="Optional path where 1 (success) / 0 (failure) will be written.  If omitted, the result is printed to STDOUT.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Produce ground-truth answer via the deterministic plan
    # ------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_dir = Path(tmp_dir)
        expected_path = tmp_dir / "expected.txt"
        subprocess.run(
            [
                sys.executable,
                str(THIS_DIR / "correct_plan_augmented.py"),
                "--output",
                str(expected_path),
            ],
            check=True,
        )
        expected_value = _extract_first_float(expected_path.read_text())

        # ------------------------------------------------------------------
        # 2️⃣  Run the LLM-powered agent
        # ------------------------------------------------------------------
        agent_out_path = tmp_dir / "agent.txt"
        verbose_path = tmp_dir / "verbose.json"

        subprocess.run(
            [
                sys.executable,
                str(THIS_DIR / "agent.py"),
                "--system_prompt_file",
                str(THIS_DIR / "agent_system_prompt.txt"),
                "--model_name",
                args.model_name,
                "--api_key",
                args.api_key,
                "--api_base",
                args.api_base,
                "--output",
                str(agent_out_path),
                "--output_verbose",
                str(verbose_path),
            ],
            check=True,
        )
        agent_value = _extract_first_float(agent_out_path.read_text())

    # ------------------------------------------------------------------
    # 3️⃣  Compare answers (tolerance ±0.05) and report
    # ------------------------------------------------------------------
    success = (
        expected_value is not None
        and agent_value is not None
        and abs(expected_value - agent_value) < 0.05
    )

    result_str = "1" if success else "0"

    if args.output:
        Path(args.output).write_text(result_str)
    else:
        # Fallback – print to STDOUT so harness can still capture the result
        print(result_str)


if __name__ == "__main__":
    main()
