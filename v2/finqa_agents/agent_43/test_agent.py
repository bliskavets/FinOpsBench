import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List

"""
A **robust** version of *test_agent.py*
--------------------------------------
Previous revision crashed when invoked with **no CLI arguments** because the
parameter `--output` was mandatory.  In some evaluation harnesses the script is
started without additional parameters, therefore the flag must be *optional*
and – when absent – the result is written to **STDOUT**.

Apart from making `--output` optional, the logic is identical:
  1. Run `correct_plan_augmented.py` to obtain the ground-truth answer.
  2. Run `agent.py` (tool-calling LLM) to get the model’s answer.
  3. Compare the two and emit `1` (match) or `0` (mismatch).
"""

###############################################################################
# -----------------------------  Helpers  ------------------------------------
###############################################################################

def _run_python_module(module_path: str, cli_args: List[str]) -> int:
    """Invoke a Python script as a subprocess and return its exit code."""
    full_cmd = [sys.executable, module_path] + cli_args
    return subprocess.call(full_cmd)


###############################################################################
# -----------------------------  Main entry  ---------------------------------
###############################################################################

def main() -> None:  # noqa: D401 – imperative style is fine here
    parser = argparse.ArgumentParser(
        description="Validate the agent's answer against the reference solution"
    )
    parser.add_argument(
        "--output",
        default=None,
        help="File to write '1' (pass) or '0' (fail). If omitted, prints to STDOUT.",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat-model name forwarded to agent.py",
    )
    parser.add_argument("--api_key", default=None, help="LLM provider API key (optional)")
    parser.add_argument("--api_base", default=None, help="LLM API base URL (optional)")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        truth_file = tmp_path / "truth.txt"
        agent_answer_file = tmp_path / "agent.txt"
        agent_verbose_file = tmp_path / "agent_verbose.json"

        # ---------------------------------------------------------------
        # 1️⃣  Ground truth via deterministic reference plan
        # ---------------------------------------------------------------
        rc_truth = _run_python_module(
            "correct_plan_augmented.py", ["--output", str(truth_file)]
        )
        if rc_truth != 0 or not truth_file.exists():
            result = "0"
            _emit_result(result, args.output)
            return
        truth_answer = truth_file.read_text().strip()

        # ---------------------------------------------------------------
        # 2️⃣  Agent execution (may call external LLM)
        # ---------------------------------------------------------------
        agent_cli = [
            "--system_prompt_file",
            "agent_system_prompt.txt",
            "--output",
            str(agent_answer_file),
            "--output_verbose",
            str(agent_verbose_file),
            "--model_name",
            args.model_name,
        ]
        if args.api_key is not None:
            agent_cli.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            agent_cli.extend(["--api_base", args.api_base])

        rc_agent = _run_python_module("agent.py", agent_cli)
        if rc_agent != 0 or not agent_answer_file.exists():
            result = "0"
            _emit_result(result, args.output)
            return
        agent_answer = agent_answer_file.read_text().strip()

        # ---------------------------------------------------------------
        # 3️⃣  Compare answers – exact match (whitespace trimmed)
        # ---------------------------------------------------------------
        result = "1" if agent_answer == truth_answer else "0"
        _emit_result(result, args.output)


def _emit_result(result: str, output_path: str | None) -> None:
    """Write *result* to *output_path* or, if None, to STDOUT."""
    if output_path:
        Path(output_path).write_text(result)
    else:
        # Fallback: print so that calling process can capture stdout
        print(result)


if __name__ == "__main__":
    main()
