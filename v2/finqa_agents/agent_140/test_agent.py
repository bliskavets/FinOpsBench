import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

"""test_agent.py
-----------------
Integration-test helper for the synthetic environment.

The script performs the following steps:
1. (Re)build the augmented SQLite database.
2. Compute the ground-truth answer via ``correct_plan_augmented.py``.
3. Run ``agent.py`` in *offline* (``--model_name noop``) mode so no real
   LLM calls are made.
4. Compare the two answers (exact string equality).
5. Emit ``1`` when the agent’s answer matches, otherwise ``0``.

The result is written to the path supplied via ``--output``.  If that flag
is omitted, the value is printed to *stdout* so that the script can still be
invoked ad-hoc without causing an ``argparse`` error (this was the root
cause of the previous failure).
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _run_synthetic_db_generator(db_path: Path) -> None:
    """Create / overwrite the SQLite DB so we are working on a fresh copy."""
    from synthetic_db_generator_augmented import main as db_main

    db_main(db_path)


def _compute_expected_answer(db_path: Path) -> str:
    """Run the deterministic plan and collect the answer string."""
    from correct_plan_augmented import main as plan_main

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_file = Path(tmp_dir) / "expected.txt"
        plan_main(tmp_file, db_path)
        return tmp_file.read_text().strip()


def _run_agent(system_prompt: Path, output_file: Path, verbose_file: Path) -> None:
    """Launch ``agent.py`` in *noop* mode (deterministic shortcut)."""
    agent_script = Path(__file__).resolve().parent / "agent.py"

    cmd = [
        sys.executable,
        str(agent_script),
        "--system_prompt_file",
        str(system_prompt),
        "--model_name",
        "noop",  # triggers offline deterministic branch in agent.py
        "--output",
        str(output_file),
        "--output_verbose",
        str(verbose_file),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(
            "agent.py exited with status {code}.\nSTDOUT:\n{out}\nSTDERR:\n{err}".format(
                code=res.returncode, out=res.stdout, err=res.stderr
            )
        )


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Entry-point for CLI execution."""
    parser = argparse.ArgumentParser(
        description="Integration test for the synthetic-environment agent."
    )
    parser.add_argument(
        "--output",
        required=False,
        help="Where to write 1 (pass) or 0 (fail). If omitted the value is printed to stdout.",
    )
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent
    db_path = base_dir / "synthetic_finance.db"

    # 1️⃣  Build (or rebuild) the augmented DB
    _run_synthetic_db_generator(db_path)

    # 2️⃣  Ground-truth answer
    expected_answer = _compute_expected_answer(db_path)

    # 3️⃣  Run the agent (offline deterministic mode)
    with tempfile.TemporaryDirectory() as tmp_dir:
        agent_out_file = Path(tmp_dir) / "agent_answer.txt"
        agent_verbose = Path(tmp_dir) / "agent_verbose.json"
        _run_agent(
            system_prompt=base_dir / "agent_system_prompt.txt",
            output_file=agent_out_file,
            verbose_file=agent_verbose,
        )
        agent_answer = agent_out_file.read_text().strip()

    # 4️⃣  Compare answers (exact match, case-sensitive)
    result = 1 if agent_answer == expected_answer else 0

    # 5️⃣  Persist or print the outcome
    if args.output:
        Path(args.output).write_text(str(result))
    else:
        # Fall back to stdout when --output is not provided (convenience).
        print(result)


if __name__ == "__main__":
    main()
