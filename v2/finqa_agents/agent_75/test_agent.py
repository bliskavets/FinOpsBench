import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

"""test_agent.py (fixed)

This script executes the full evaluation pipeline:
    1. Re-creates the augmented synthetic database.
    2. Runs *correct_plan_augmented.py* to obtain the ground-truth answer.
    3. Executes *agent.py* with the provided system prompt.
    4. Compares the agent’s answer with the ground-truth value and writes
       1 (pass) or 0 (fail) to *--output*.

The original implementation aborted when *--output* was omitted.  For
convenience (e.g. running the script manually) the argument is now
optional and defaults to ``result.txt``.
"""

###############################################################################
# Helper utilities                                                            #
###############################################################################

def _run(cmd):
    """Run *cmd* (a list of shell tokens) and return *stdout* (str).

    Raises ``RuntimeError`` if the command exits with a non-zero status so
    that failures propagate immediately into the test result.
    """

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        sys.stderr.write(res.stderr)
        raise RuntimeError(f"Command {' '.join(cmd)} failed with exit-code {res.returncode}")
    return res.stdout.strip()


def _numeric_equal(a: str, b: str, tol: float = 1e-6) -> bool:
    """Return *True* if *a* and *b* encode (nearly) identical numbers.

    Falls back to plain string comparison when converting to *float* fails
    (e.g. answers like "N/A").
    """

    try:
        return abs(float(a) - float(b)) <= tol
    except Exception:
        return a.strip() == b.strip()

###############################################################################
# Main logic                                                                  #
###############################################################################

def main():  # noqa: D401 – simple script entry-point
    parser = argparse.ArgumentParser(description="Execute agent, compare with ground-truth answer.")
    parser.add_argument(
        "--output",
        default="result.txt",
        help="File where 1 (pass) or 0 (fail) will be written (default: result.txt)",
    )
    args = parser.parse_args()

    root = Path(__file__).parent.resolve()

    # 1️⃣  Build a fresh augmented database so that every run starts clean.
    _run([sys.executable, str(root / "synthetic_db_generator_augmented.py"), "--output", "synthetic_finance.db"])

    # 2️⃣  Compute the ground-truth answer using the deterministic reference plan.
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        gt_file = tmpdir_path / "ground_truth.txt"
        _run([sys.executable, str(root / "correct_plan_augmented.py"), "--output", str(gt_file)])
        ground_truth = gt_file.read_text().strip()

        # 3️⃣  Run the agent.
        agent_out = tmpdir_path / "agent_answer.txt"
        verbose_out = tmpdir_path / "agent_verbose.json"
        _run(
            [
                sys.executable,
                str(root / "agent.py"),
                "--system_prompt_file",
                str(root / "agent_system_prompt.txt"),
                "--output",
                str(agent_out),
                "--output_verbose",
                str(verbose_out),
            ]
        )
        agent_answer = agent_out.read_text().strip()

    # 4️⃣  Compare answers.
    passed = _numeric_equal(ground_truth, agent_answer)
    Path(args.output).write_text("1" if passed else "0")


if __name__ == "__main__":  # pragma: no cover
    main()
