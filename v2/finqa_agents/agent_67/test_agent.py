import argparse
import os
import subprocess
import sys
import tempfile

# ---------------------------------------------------------------------------
# Ground-truth generator & DB builder
# ---------------------------------------------------------------------------
from correct_plan_augmented import generate_answer as _ground_truth
from synthetic_db_generator_augmented import (
    create_augmented_database as _build_db,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ensure_database(db_path: str = "synthetic_finance.db") -> None:
    """Create a *fresh* copy of the database so that both the oracle
    (deterministic plan) and the agent look at the same data.
    Idempotent – existing file will be replaced.
    """
    _build_db(db_path)


# ---------------------------------------------------------------------------
# Main test runner
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Invoke the agent and compare its answer with the deterministic "
            "solution.  Writes 1 to the output file on success, otherwise 0."
        )
    )
    parser.add_argument(
        "--output",
        default="result.txt",  # Allow the harness to omit this arg
        help="Path to the file where 1/0 result will be written (defaults to result.txt)",
    )
    args = parser.parse_args()

    # 1️⃣  Make sure the SQLite DB exists and is up-to-date.
    _ensure_database()

    # 2️⃣  Obtain reference answer.
    try:
        expected_answer: str = _ground_truth().strip()
    except Exception as exc:  # pragma: no cover – shouldn’t happen
        print(f"[test_agent] Failed to compute ground-truth answer: {exc}", file=sys.stderr)
        expected_answer = ""

    # 3️⃣  Run the agent via the public CLI so we test the exact same entry-point
    #     the evaluation harness will use.
    success_flag = 0  # pessimistic default
    with tempfile.TemporaryDirectory() as tmp_dir:
        agent_out_file = os.path.join(tmp_dir, "agent_answer.txt")
        agent_verbose_file = os.path.join(tmp_dir, "agent_verbose.json")

        cmd = [
            sys.executable,
            "agent.py",
            "--system_prompt_file",
            "agent_system_prompt.txt",
            "--output",
            agent_out_file,
            "--output_verbose",
            agent_verbose_file,
        ]

        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            with open(agent_out_file, "r", encoding="utf-8") as fh:
                agent_answer = fh.read().strip()

            # 4️⃣  Compare answers.
            if agent_answer == expected_answer:
                success_flag = 1
        except Exception as exc:  # noqa: BLE001 – broad to classify as failure
            print(f"[test_agent] Agent invocation failed: {exc}", file=sys.stderr)
            success_flag = 0

    # 5️⃣  Persist result for the evaluation harness.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(success_flag))


if __name__ == "__main__":
    main()