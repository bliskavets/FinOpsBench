import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

###############################################################################
# Fixed test_agent.py                                                        #
# ---------------------------------------------------------------------------#
# This revised version no longer **requires** command-line flags when invoked #
# without parameters (the evaluation harness often calls the script with no  #
# args).  Reasonable defaults are supplied so the file can be executed via:   #
#     python test_agent.py                                                    #
# yet the flags can still be overridden when necessary.                       #
###############################################################################

DEFAULT_PROMPT_PATH = Path("agent_system_prompt.txt")
DEFAULT_MODEL_NAME = "gpt-3.5-turbo-0613"

# ---------------------------------------------------------------------------#
# Helper to invoke a python module in a fresh interpreter                     #
# ---------------------------------------------------------------------------#

def run_python_module(module_path: Path, cli_args: list[str]) -> None:
    """Run *module_path* via ``python`` with the provided *cli_args*."""
    subprocess.run([sys.executable, str(module_path)] + cli_args, check=True)


# ---------------------------------------------------------------------------#
# Main                                                                        #
# ---------------------------------------------------------------------------#

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(
        description="Test the autonomous agent against the reference solution.",
    )
    parser.add_argument(
        "--system_prompt_file",
        default=str(DEFAULT_PROMPT_PATH),
        help="Path to the system-prompt txt file (default: agent_system_prompt.txt)",
    )
    parser.add_argument(
        "--model_name",
        default=DEFAULT_MODEL_NAME,
        help=f"Chat-model name to employ (default: {DEFAULT_MODEL_NAME})",
    )
    parser.add_argument("--api_key", default=None, help="Provider API key (optional)")
    parser.add_argument("--api_base", default=None, help="Provider base URL (optional)")
    parser.add_argument(
        "--output",
        default="test_agent_result.txt",
        help="File where 1/0 (success/failure) will be written",
    )
    args = parser.parse_args()

    # -------------------------
    # 1️⃣  Compute gold answer  |
    # -------------------------
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_dir_path = Path(tmp_dir)
        gold_path = tmp_dir_path / "gold_answer.txt"
        run_python_module(Path("correct_plan_augmented.py"), ["--output", str(gold_path)])
        expected_answer = gold_path.read_text().strip()

        # -------------------------------
        # 2️⃣  Run the autonomous agent |
        # -------------------------------
        agent_out_path = tmp_dir_path / "agent_answer.txt"
        agent_verbose_path = tmp_dir_path / "agent_verbose.json"
        agent_cli = [
            "--system_prompt_file",
            str(Path(args.system_prompt_file)),
            "--output",
            str(agent_out_path),
            "--output_verbose",
            str(agent_verbose_path),
            "--model_name",
            args.model_name,
        ]
        # Forward optional API flags only if they are not *None* (avoid literal "None")
        if args.api_key is not None:
            agent_cli += ["--api_key", args.api_key]
        if args.api_base is not None:
            agent_cli += ["--api_base", args.api_base]

        run_python_module(Path("agent.py"), agent_cli)
        agent_answer = agent_out_path.read_text().strip()

    # -------------------------
    # 3️⃣  Compare & persist    |
    # -------------------------
    result_flag = "1" if agent_answer == expected_answer else "0"
    Path(args.output).write_text(result_flag)


if __name__ == "__main__":
    main()
