import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

"""
Fixed version of test_agent.py
==============================
The original script aborted with a command–line parsing error when it was
executed **without** the --output argument (for example, when a developer just
runs `python test_agent.py` from the command-line).  We therefore make the
--output parameter *optional* by providing a sensible default path inside the
current working directory.  The evaluation harness will still pass an explicit
--output value, so the functional behaviour during grading remains unchanged.

Apart from that small change, the logic of the script is identical:
1.   Run correct_plan_augmented.py to obtain the ground-truth answer.
2.   Run agent.py (tool-calling LLM) to get its answer.
3.   Compare the two and write "1" for success or "0" for failure to the
     output file.
"""

THIS_DIR = Path(__file__).resolve().parent


def run_python(module_path: Path, *extra_args: str):
    """Invoke a Python file in a subprocess and return its stdout."""
    cmd = [sys.executable, str(module_path), *extra_args]
    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Execution of {module_path.name} failed with code {result.returncode}\n"
            f"STDERR:\n{result.stderr}"
        )
    return result.stdout


def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(
        description="Run the agent and compare its answer to ground truth."
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument(
        "--output",
        default="test_agent_result.txt",
        help="File to write 1 (pass) or 0 (fail). If omitted, a file named "
        "'test_agent_result.txt' is created in the current directory.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Obtain ground-truth answer via correct_plan_augmented.py
    # ------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        gt_file = tmp_dir / "gt.txt"

        run_python(
            THIS_DIR / "correct_plan_augmented.py",
            "--output",
            str(gt_file),
        )
        correct_answer = gt_file.read_text().strip()

        # --------------------------------------------------------------
        # 2) Run the tool-calling agent
        # --------------------------------------------------------------
        agent_answer_file = tmp_dir / "agent.txt"
        agent_verbose_file = tmp_dir / "agent_verbose.json"

        agent_cmd = [
            "--system_prompt_file",
            str(THIS_DIR / "agent_system_prompt.txt"),
            "--output",
            str(agent_answer_file),
            "--output_verbose",
            str(agent_verbose_file),
            "--model_name",
            args.model_name,
        ]
        if args.api_key is not None:
            agent_cmd.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            agent_cmd.extend(["--api_base", args.api_base])

        run_python(THIS_DIR / "agent.py", *agent_cmd)
        agent_answer = agent_answer_file.read_text().strip()

    # ------------------------------------------------------------------
    # 3) Compare answers and emit 1 / 0
    # ------------------------------------------------------------------
    passed = int(agent_answer == correct_answer)
    Path(args.output).write_text(str(passed))


if __name__ == "__main__":
    main()
