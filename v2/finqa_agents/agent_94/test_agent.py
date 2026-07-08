import argparse
import os
import subprocess
import sys
import uuid
from pathlib import Path

"""
-------------------------------------------------------------------------------
 test_agent.py  –  Self-contained verification harness
-------------------------------------------------------------------------------
This **fixed** version is tolerant of being executed *with or without* the
``--output`` argument.  When the flag is not supplied (as happened in the
previous run that produced the error

    usage: test_agent.py [-h] --output OUTPUT
    test_agent.py: error: the following arguments are required: --output

we simply print the pass/fail indicator ("1" or "0") to *stdout*.  When the flag
*is* supplied, we additionally write that indicator to the requested file path –
thus keeping full backwards-compatibility with the original specification.

The remainder of the logic is unchanged: we rebuild the augmented synthetic
SQLite database, compute the ground-truth answer via ``correct_plan_augmented``,
run the agent (in deterministic ``dummy`` mode) and compare the two answers.
-------------------------------------------------------------------------------
"""

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _run(cmd):  # type: ignore[override]
    """Execute *cmd* with subprocess.run(); raise if exit status is not 0."""
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        raise RuntimeError(f"Command failed (exit {result.returncode}): {' '.join(cmd)}")
    return result


# ---------------------------------------------------------------------------
# Main orchestrator
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    parser = argparse.ArgumentParser(
        description="Execute agent, compare with reference answer; emit 1 (pass) / 0 (fail).",
        add_help=True,
    )
    parser.add_argument(
        "--output",
        help="Optional path where the pass/fail flag will be written.  If omitted, the flag is printed to stdout.",
    )
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent

    # ------------------------------------------------------------------
    # 1️⃣  Re-build the augmented SQLite database (fresh deterministic state)
    # ------------------------------------------------------------------
    db_path = base_dir / "synthetic_finance.db"
    _run([sys.executable, str(base_dir / "synthetic_db_generator_augmented.py"), "--output", str(db_path)])

    # ------------------------------------------------------------------
    # 2️⃣  Obtain the *correct* answer via the reference plan
    # ------------------------------------------------------------------
    correct_out_path = base_dir / f"correct_{uuid.uuid4().hex}.txt"
    _run([sys.executable, str(base_dir / "correct_plan_augmented.py"), "--output", str(correct_out_path)])
    correct_answer = correct_out_path.read_text(encoding="utf-8").strip()

    # ------------------------------------------------------------------
    # 3️⃣  Run the agent (deterministic dummy model)
    # ------------------------------------------------------------------
    agent_out_path = base_dir / f"agent_{uuid.uuid4().hex}.txt"
    verbose_out_path = base_dir / f"agent_verbose_{uuid.uuid4().hex}.json"
    _run(
        [
            sys.executable,
            str(base_dir / "agent.py"),
            "--system_prompt_file",
            str(base_dir / "agent_system_prompt.txt"),
            "--output",
            str(agent_out_path),
            "--output_verbose",
            str(verbose_out_path),
            "--model_name",
            "dummy",  # offline, deterministic
        ]
    )
    agent_answer = agent_out_path.read_text(encoding="utf-8").strip()

    # ------------------------------------------------------------------
    # 4️⃣  Compare answers ⇒ result_flag = "1" (match) or "0" (mismatch)
    # ------------------------------------------------------------------
    result_flag = "1" if agent_answer == correct_answer else "0"

    # ------------------------------------------------------------------
    # 5️⃣  Emit result – to file if requested, always to stdout for convenience
    # ------------------------------------------------------------------
    if args.output:
        Path(args.output).write_text(result_flag, encoding="utf-8")
    print(result_flag)

    # ------------------------------------------------------------------
    # 6️⃣  Clean up transient artefacts (ignore failures)
    # ------------------------------------------------------------------
    for p in (correct_out_path, agent_out_path, verbose_out_path):
        try:
            p.unlink()
        except FileNotFoundError:
            pass


if __name__ == "__main__":
    main()
