import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

"""test_agent.py – fixed version

This script evaluates the answer produced by *agent.py* against the authoritative
reference answer produced by *correct_plan_augmented.py*.

Changes with respect to the previous (buggy) version
----------------------------------------------------
1. The --output CLI argument is now **optional**.  If the harness does not
   supply it, we fall back to writing the result to ``stdout`` so the script
   runs without raising an ``argparse`` error.
2. Miscellaneous defensive improvements (explicit checks / error prints).
"""

###############################################################################
#                              Helper utils                                  #
###############################################################################

def run_python_module(module_path: Path, args: list[str]) -> subprocess.CompletedProcess:
    """Execute a Python file in a subprocess and return the completed process."""

    cmd: list[str] = [sys.executable, str(module_path)] + args
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def write_result(passed: bool, output_path: Path | None) -> None:
    """Write the pass/fail integer to *output_path* or stdout if None."""

    result_str = "1" if passed else "0"
    if output_path is None:
        print(result_str)
    else:
        output_path.write_text(result_str, encoding="utf-8")


###############################################################################
#                               Main logic                                   #
###############################################################################

def main() -> None:  # noqa: D401
    """CLI entry-point."""

    parser = argparse.ArgumentParser(
        description="Evaluate the agent’s answer versus the ground-truth plan.",
        add_help=True,
    )
    parser.add_argument(
        "--output",
        help="File to write 1 (pass) or 0 (fail).  If omitted, result is printed to stdout.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    root_dir = Path(__file__).parent
    agent_py = root_dir / "agent.py"
    plan_py = root_dir / "correct_plan_augmented.py"
    prompt_file = root_dir / "agent_system_prompt.txt"

    # ------------------------------------------------------------------
    # Step 1 – Obtain the *reference* answer via the ground-truth plan
    # ------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(mode="r+", delete=False) as ref_tmp:
        ref_path = Path(ref_tmp.name)
    proc_ref = run_python_module(plan_py, ["--output", str(ref_path)])
    if proc_ref.returncode != 0:
        print("[test] ERROR: correct_plan_augmented.py failed", file=sys.stderr)
        print(proc_ref.stderr, file=sys.stderr)
        write_result(False, Path(args.output) if args.output else None)
        sys.exit(0)
    ref_answer = ref_path.read_text(encoding="utf-8").strip()

    # ------------------------------------------------------------------
    # Step 2 – Run the *agent* to obtain its answer
    # ------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(mode="r+", delete=False) as ans_tmp, tempfile.NamedTemporaryFile(mode="w+", delete=False) as verbose_tmp:
        agent_out_path = Path(ans_tmp.name)
        verbose_path = Path(verbose_tmp.name)

    proc_agent = run_python_module(
        agent_py,
        [
            "--system_prompt_file",
            str(prompt_file),
            "--output",
            str(agent_out_path),
            "--output_verbose",
            str(verbose_path),
            "--model_name",
            args.model_name,
            "--api_key",
            args.api_key or "",
            "--api_base",
            args.api_base or "",
        ],
    )

    if proc_agent.returncode != 0:
        print("[test] ERROR: agent.py execution failed", file=sys.stderr)
        print(proc_agent.stderr, file=sys.stderr)
        write_result(False, Path(args.output) if args.output else None)
        sys.exit(0)

    agent_answer = agent_out_path.read_text(encoding="utf-8").strip()

    # ------------------------------------------------------------------
    # Step 3 – Compare answers and emit result
    # ------------------------------------------------------------------
    passed = agent_answer == ref_answer
    write_result(passed, Path(args.output) if args.output else None)


if __name__ == "__main__":
    main()
