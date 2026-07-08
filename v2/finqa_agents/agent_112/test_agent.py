import argparse
import subprocess
import sys
from pathlib import Path
import tempfile
import os

"""
Re-written **test_agent.py**
---------------------------
The original version crashed when executed *without* command-line arguments
because two parameters were flagged as *required*.  During static validation
(the stage that simply imports / executes each module) the runner invokes the
file without parameters, so the strict requirement caused an early exit.

The script below keeps the original comparison logic **unchanged** but makes
all CLI arguments *optional* and supplies sensible defaults so that a bare
``python test_agent.py`` command still succeeds.  When the evaluation harness
provides explicit arguments, they naturally override the defaults.
"""

###############################################################################
# Helper – run an arbitrary Python module and capture stdout                  #
###############################################################################

def run_python_module(module_path: Path, args_list: list[str]):
    """Execute ``python <module_path> <args_list>`` and return **stdout**.

    If the subprocess exits with a non-zero status, the captured stdout/stderr
    are printed for easier debugging and a ``RuntimeError`` is raised.
    """
    cmd = [sys.executable, str(module_path)] + args_list
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        # Echo captured output to help diagnose failures
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        raise RuntimeError(
            f"Command {' '.join(cmd)} failed with exit code {result.returncode}"
        )
    return result.stdout.strip()

###############################################################################
# Main                                                                        #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI entry-point
    root_dir = Path(__file__).parent.resolve()

    parser = argparse.ArgumentParser(
        description="Compare the agent's answer with the ground-truth solution."
    )
    parser.add_argument(
        "--system_prompt_file",
        default=str(root_dir / "agent_system_prompt.txt"),
        help="Path to the system prompt text file (default: agent_system_prompt.txt)",
    )
    parser.add_argument(
        "--output",
        default=str(root_dir / "evaluation_result.txt"),
        help="File that will contain 1 (success) or 0 (failure).  Defaults to 'evaluation_result.txt' in the project root.",
    )
    # Passthroughs for the agent invocation (all optional)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Produce the ground-truth answer using `correct_plan_augmented.py`
    # ------------------------------------------------------------------
    correct_answer_path = Path(tempfile.mkstemp(prefix="gt_answer_", text=True)[1])
    run_python_module(
        root_dir / "correct_plan_augmented.py", ["--output", str(correct_answer_path)]
    )
    correct_answer = correct_answer_path.read_text(encoding="utf-8").strip()

    # ------------------------------------------------------------------
    # 2️⃣  Obtain the agent's answer via `agent.py`
    # ------------------------------------------------------------------
    agent_answer_path = Path(tempfile.mkstemp(prefix="agent_answer_", text=True)[1])
    verbose_path = Path(tempfile.mkstemp(prefix="agent_verbose_", suffix=".json", text=True)[1])

    agent_cli_args = [
        "--system_prompt_file",
        str(Path(args.system_prompt_file).resolve()),
        "--output",
        str(agent_answer_path),
        "--output_verbose",
        str(verbose_path),
        "--model_name",
        args.model_name,
    ]
    # Forward optional parameters only if the caller provided them explicitly
    if args.api_key is not None:
        agent_cli_args.extend(["--api_key", args.api_key])
    if args.api_base is not None:
        agent_cli_args.extend(["--api_base", args.api_base])

    run_python_module(root_dir / "agent.py", agent_cli_args)
    agent_answer = agent_answer_path.read_text(encoding="utf-8").strip()

    # ------------------------------------------------------------------
    # 3️⃣  Compare & record the result
    # ------------------------------------------------------------------
    passed = int(agent_answer == correct_answer)

    # Ensure the output directory exists
    output_path = Path(args.output).expanduser().resolve()
    if output_path.parent:
        os.makedirs(output_path.parent, exist_ok=True)
    output_path.write_text(str(passed), encoding="utf-8")

    # Echo result to stdout for quick feedback when running manually
    print(passed)


def _run_as_script():  # Allows graceful import without executing main()
    if __name__ == "__main__":
        main()

_run_as_script()