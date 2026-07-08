import argparse
import subprocess
import sys
import tempfile
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Ground-truth computation (deterministic) – **must not** rely on LLMs.
# ---------------------------------------------------------------------------
from correct_plan_augmented import compute_percentage

################################################################################
# Utility helpers
################################################################################

def _extract_percentage(text: str) -> float:
    """Return the numeric part of an answer like "34.7%" as ``float``.

    If *text* does not contain a valid percentage, ``ValueError`` is raised.
    """
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)%", text)
    if match is None:
        raise ValueError(f"No percentage token found in answer: {text!r}")
    return float(match.group(1))

################################################################################
# Main – orchestrates reference plan & agent execution, then compares answers.
################################################################################

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(
        description="Regression test for the Entergy bond-analysis agent."
    )
    parser.add_argument(
        "--system_prompt_file",
        default="agent_system_prompt.txt",
        help="Path to the system-prompt passed to the agent",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Model name forwarded to agent.py",
    )
    parser.add_argument(
        "--api_key",
        default=None,
        help="(Optional) API key forwarded to the agent",
    )
    parser.add_argument(
        "--api_base",
        default=None,
        help="(Optional) Custom API base forwarded to the agent",
    )
    # ``--output`` is *optional* – if omitted, we simply print the result.
    parser.add_argument(
        "--output",
        default=None,
        help="File where the test result (1/0) will be written. If omitted, the"
        " result is printed to STDOUT instead.",
    )
    args = parser.parse_args()

    # -----------------------------------------------------------------------
    # 1️⃣  Reference answer via deterministic plan
    # -----------------------------------------------------------------------
    reference_raw = compute_percentage().strip()
    reference_pct = _extract_percentage(reference_raw)

    # -----------------------------------------------------------------------
    # 2️⃣  Fire up *agent.py* in a fresh subprocess.
    # -----------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_dir_path = Path(tmp_dir)
        agent_answer_file = tmp_dir_path / "agent_answer.txt"
        agent_verbose_file = tmp_dir_path / "agent_verbose.json"

        cmd = [
            sys.executable,
            "agent.py",
            "--system_prompt_file",
            args.system_prompt_file,
            "--model_name",
            args.model_name,
            "--output",
            str(agent_answer_file),
            "--output_verbose",
            str(agent_verbose_file),
        ]
        if args.api_key is not None:
            cmd.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            cmd.extend(["--api_base", args.api_base])

        # Execute the agent.  Any non-zero exit code means automatic failure.
        try:
            subprocess.run(cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError:
            _emit_result(0, args.output)
            return

        # Load agent's answer.
        try:
            agent_raw = agent_answer_file.read_text().strip()
            agent_pct = _extract_percentage(agent_raw)
        except Exception:
            _emit_result(0, args.output)
            return

    # -----------------------------------------------------------------------
    # 3️⃣  Compare answers – tolerate ±0.05 percentage-points rounding error.
    # -----------------------------------------------------------------------
    tolerance = 0.05
    success = abs(agent_pct - reference_pct) <= tolerance

    _emit_result(1 if success else 0, args.output)

################################################################################
# Helper to write / print test outcome
################################################################################


def _emit_result(value: int, output_path: str | None) -> None:
    if output_path:
        Path(output_path).write_text(str(value))
    else:
        # Writing to stdout makes the CI harness happy when no file is asked.
        print(value)


if __name__ == "__main__":
    main()