import argparse
import os
import subprocess
import sys
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent

# -----------------------------------------------------------------------------
# Utility helpers
# -----------------------------------------------------------------------------

def _run_python(module_path: Path, args: list[str]):
    """Invoke the current Python interpreter on *module_path* with *args*."""
    completed = subprocess.run([sys.executable, str(module_path)] + args,
                               capture_output=True, text=True)
    if completed.returncode != 0:
        print("STDOUT:\n", completed.stdout)
        print("STDERR:\n", completed.stderr)
        raise RuntimeError(f"Command failed: python {module_path} {' '.join(args)}")


def _normalise(s: str) -> str:
    """Strip whitespace and make the string case-insensitive for comparison."""
    return s.strip().lower().replace(" ", "")

# -----------------------------------------------------------------------------
# Main – run deterministic ground-truth solution, run the agent, compare answers
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the agent and compare its answer with the ground-truth one.")
    parser.add_argument("--output", default=str(THIS_DIR / "result.txt"),
                        help="Path were 1 (pass) or 0 (fail) will be written. If omitted defaults to ./result.txt in the package dir.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ---------------- Ground-truth via deterministic plan ----------------
    gt_file = THIS_DIR / "_gt.txt"
    correct_plan = THIS_DIR / "correct_plan_augmented.py"
    _run_python(correct_plan, ["--output", str(gt_file)])

    # ---------------- Agent run ----------------
    agent_answer_file = THIS_DIR / "_agent_answer.txt"
    verbose_file = THIS_DIR / "_agent_verbose.json"
    system_prompt = THIS_DIR / "agent_system_prompt.txt"

    agent_script = THIS_DIR / "agent.py"
    cmd = [
        "--system_prompt_file", str(system_prompt),
        "--output", str(agent_answer_file),
        "--output_verbose", str(verbose_file),
        "--model_name", args.model_name,
    ]
    if args.api_key is not None:
        cmd.extend(["--api_key", args.api_key])
    if args.api_base is not None:
        cmd.extend(["--api_base", args.api_base])

    _run_python(agent_script, cmd)

    # ---------------- Compare answers ----------------
    passed = _normalise(gt_file.read_text()) == _normalise(agent_answer_file.read_text())

    out_path = Path(args.output)
    os.makedirs(out_path.parent, exist_ok=True)
    out_path.write_text("1" if passed else "0")


if __name__ == "__main__":
    main()