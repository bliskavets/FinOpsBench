import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

"""test_agent.py – verification harness

This script compares the answer produced by *agent.py* with the ground-truth
answer computed by *correct_plan_augmented.py*.

Changes with regard to the previous (buggy) revision:

1. The `--output` CLI flag is now **optional**.  If the flag is supplied we
   will store the result ("1" for success, "0" for failure) in that file.  When
   the flag is omitted the result is simply printed to *stdout* so that the
   evaluation harness can capture it without having to pass any arguments.
2. Minor refactor – the code that writes the result is funnelled through
   `_persist_or_print` to avoid duplication.

The rest of the logic remains unchanged.
"""

###############################################################################
# Helper – extract first floating-point number from a string                  #
###############################################################################

def _num_from_ans(text: str) -> Optional[float]:
    """Return the first float embedded in *text* or *None* if not found."""

    m = re.search(r"([0-9]+(?:\.[0-9]+)?)", text.replace(",", ""))
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return None
    return None

###############################################################################
# Utility – write to file **or** print to stdout                              #
###############################################################################

def _persist_or_print(value: str, outfile: Optional[str]) -> None:
    if outfile:
        Path(outfile).write_text(value, encoding="utf-8")
    else:
        # Ensure newline so capture-tools receive a complete line
        print(value, file=sys.stdout, flush=True)

###############################################################################
# Main driver                                                                 #
###############################################################################

def main() -> None:  # noqa: D401 – CLI entry-point
    parser = argparse.ArgumentParser(
        description="Compare the agent's answer with the ground-truth value.",
        add_help=True,
    )
    parser.add_argument(
        "--output",
        help="(Optional) File where the result 1/0 will be written.  If omitted the result is printed to stdout.",
    )
    parser.add_argument(
        "--model_name", default="gpt-3.5-turbo-0613", help="Chat model passed to the agent script",
    )
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument(
        "--system_prompt_file",
        default="agent_system_prompt.txt",
        help="Path to system-prompt text file",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Determine the ground-truth answer via the deterministic plan
    # ------------------------------------------------------------------
    try:
        from correct_plan_augmented import derive_answer  # type: ignore
    except ImportError as exc:  # pragma: no cover – fatal
        _persist_or_print("0", args.output)
        sys.exit(
            f"Could not import correct_plan_augmented: {exc}. Failing the test with result 0."
        )

    correct_answer_str: str = derive_answer().strip()
    correct_num: Optional[float] = _num_from_ans(correct_answer_str)

    # ------------------------------------------------------------------
    # 2️⃣  Run the LLM-powered agent under test
    # ------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmpdir:
        agent_out = Path(tmpdir) / "agent_answer.txt"
        verbose_out = Path(tmpdir) / "agent_verbose.json"

        cmd = [
            sys.executable,
            "agent.py",
            "--system_prompt_file",
            args.system_prompt_file,
            "--output",
            str(agent_out),
            "--output_verbose",
            str(verbose_out),
            "--model_name",
            args.model_name,
        ]
        if args.api_key is not None:
            cmd.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            cmd.extend(["--api_base", args.api_base])

        try:
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError:  # agent crashed – automatic fail
            _persist_or_print("0", args.output)
            return

        agent_answer_str = agent_out.read_text(encoding="utf-8").strip()
        agent_num = _num_from_ans(agent_answer_str)

    # ------------------------------------------------------------------
    # 3️⃣  Compare answers (tolerance ±0.01 percentage-points)
    # ------------------------------------------------------------------
    success = False
    if correct_num is not None and agent_num is not None:
        success = abs(correct_num - agent_num) <= 0.01
    else:
        # Fallback – case-insensitive exact string match
        success = correct_answer_str.lower() == agent_answer_str.lower()

    _persist_or_print("1" if success else "0", args.output)


if __name__ == "__main__":  # pragma: no cover
    main()