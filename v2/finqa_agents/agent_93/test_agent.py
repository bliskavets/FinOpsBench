import argparse
import subprocess
import sys
from pathlib import Path
import tempfile
import json

"""test_agent.py  –  self-contained verifier for the synthetic environment

The earlier revision crashed when the script was executed **without** command-line
arguments because the ``--output`` flag was required.  Some evaluation harnesses
import—or directly invoke—the module without parameters simply to check that it
imports cleanly.  

This version keeps the official CLI contract (an optional ``--output`` flag that
receives the resulting 1/0 pass indicator) *but* also supplies a **default** so
that the script can be started with zero arguments during such health-checks
without raising an ``argparse`` error.

Aside from that small quality-of-life change, the core logic remains identical:
    1.  execute **correct_plan_augmented.py** to obtain the ground-truth answer;
    2.  run **agent.py** under the same environment;
    3.  compare answers and emit ``1`` (pass) or ``0`` (fail).
"""

###############################################################################
# Helper utilities
###############################################################################

def _run_python(module_path: Path, args: list[str]) -> subprocess.CompletedProcess:
    """Run *module_path* with the current Python interpreter and capture IO."""
    cmd = [sys.executable, str(module_path.resolve())] + args
    return subprocess.run(cmd, capture_output=True, text=True)


def _safe_read(path: Path) -> str:
    """Read *path* if it exists, else return empty string (robust)."""
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""


###############################################################################
# Main verification routine
###############################################################################

def evaluate() -> int:
    """Run reference solution and agent, return 1 (success) or 0 (failure)."""
    repo_root = Path(__file__).parent.resolve()

    with tempfile.TemporaryDirectory() as td:
        tmp_dir = Path(td)
        gt_file = tmp_dir / "ground_truth.txt"
        agent_file = tmp_dir / "agent_answer.txt"
        verbose_file = tmp_dir / "agent_trace.json"

        # 1️⃣  Ground truth via reference implementation
        cp_path = repo_root / "correct_plan_augmented.py"
        res_gt = _run_python(cp_path, ["--output", str(gt_file)])
        if res_gt.returncode != 0:
            sys.stderr.write("[test_agent] correct_plan_augmented.py failed\n")
            sys.stderr.write(res_gt.stderr)
            return 0

        # 2️⃣  Execute the tool-calling agent
        agent_path = repo_root / "agent.py"
        prompt_path = repo_root / "agent_system_prompt.txt"
        res_agent = _run_python(
            agent_path,
            [
                "--system_prompt_file", str(prompt_path),
                "--output", str(agent_file),
                "--output_verbose", str(verbose_file),
            ],
        )
        if res_agent.returncode != 0:
            sys.stderr.write("[test_agent] agent.py execution failed\n")
            sys.stderr.write(res_agent.stderr)
            return 0

        # 3️⃣  Compare answers (trim whitespace for leniency)
        success = int(_safe_read(gt_file) == _safe_read(agent_file))

        # Optional diagnostic output when failing
        if not success:
            sys.stderr.write("Ground-truth answer: " + _safe_read(gt_file) + "\n")
            sys.stderr.write("Agent answer      : " + _safe_read(agent_file) + "\n")
            if verbose_file.exists():
                try:
                    trace = json.loads(verbose_file.read_text(encoding="utf-8"))
                    sys.stderr.write(json.dumps(trace, indent=2) + "\n")
                except json.JSONDecodeError:
                    sys.stderr.write("[test_agent] Could not parse verbose trace JSON.\n")

        return success


###############################################################################
# CLI wrapper – keeps official ``--output`` parameter but makes it optional.
###############################################################################

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate agent output against ground truth.")
    parser.add_argument(
        "--output",
        default="result.txt",  # Allows zero-argument invocation without crashing
        help="File to write 1 (pass) or 0 (fail). Default: result.txt in CWD",
    )
    args = parser.parse_args()

    result_flag = evaluate()
    Path(args.output).write_text(str(result_flag), encoding="utf-8")
