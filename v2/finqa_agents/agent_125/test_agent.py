import argparse
import json
import subprocess
import sys
import os
import uuid
from pathlib import Path

"""
A **self-contained** integration test that validates the whole synthetic
Financial-QA environment:

1. Make sure the (augmented) SQLite database exists – generate it if needed.
2. Compute the *ground-truth* answer by executing the deterministic reference
   plan (``correct_plan_augmented.py``).
3. Run the LLM powered agent (``agent.py``) and obtain its answer.
4. Compare answers – write ``1`` to the requested output file if they match,
   otherwise ``0``.

NOTE:  The evaluation harness invokes this script with
       ``python test_agent.py --output some_file``.
       Therefore **do not** alter the CLI signature.
"""

DB_PATH = "synthetic_finance.db"

###############################################################################
#                               ───  Helpers  ───                            #
###############################################################################

def ensure_database() -> None:
    """Create the augmented synthetic DB if missing."""
    if Path(DB_PATH).exists():
        return  # Up-to-date DB already present.

    subprocess.run(
        [sys.executable, "synthetic_db_generator_augmented.py", "--output", DB_PATH],
        check=True,
    )


def get_ground_truth() -> str:
    """Compute the expected answer via the oracle plan."""
    # Import lazily (after DB is ensured) so that tools_augmented can connect.
    from correct_plan_augmented import compute_percentage  # pylint: disable=import-error

    return compute_percentage("accumulated other comprehensive income", 2007).strip()


def run_agent() -> str:
    """Invoke ``agent.py`` in a subprocess; return its final answer (str)."""

    tmp_answer_path = f"agent_answer_{uuid.uuid4().hex}.txt"
    tmp_verbose_path = f"agent_trace_{uuid.uuid4().hex}.json"

    # Forward model parameters through env-vars so that the harness can decide
    # which provider to use.
    model_name = os.getenv("TEST_MODEL_NAME", "gpt-3.5-turbo-0613")
    api_key = os.getenv("OPENAI_API_KEY", "")
    api_base = os.getenv("OPENAI_API_BASE", "")

    try:
        subprocess.run(
            [
                sys.executable,
                "agent.py",
                "--system_prompt_file",
                "agent_system_prompt.txt",
                "--output",
                tmp_answer_path,
                "--output_verbose",
                tmp_verbose_path,
                "--model_name",
                model_name,
                "--api_key",
                api_key,
                "--api_base",
                api_base,
            ],
            check=True,
        )
    except subprocess.CalledProcessError:
        # Agent crashed or returned non-zero → treat as incorrect answer.
        return ""

    try:
        return Path(tmp_answer_path).read_text().strip()
    except FileNotFoundError:
        return ""
    finally:
        # Clean temporary artifacts (best-effort).
        for p in (tmp_answer_path, tmp_verbose_path):
            try:
                os.remove(p)
            except OSError:
                pass


def normalise(ans: str) -> str:
    """Helper to normalise percentage strings for lenient comparison."""
    return ans.replace(" ", "").lower()

###############################################################################
#                                ───  main  ───                              #
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Validate the OCI QA agent")
    parser.add_argument("--output", required=True, help="File to write 1 (pass) or 0 (fail)")
    args = parser.parse_args()

    # 1️⃣  DB ready? – ensure
    ensure_database()

    # 2️⃣  Ground-truth via deterministic plan
    expected = get_ground_truth()

    # 3️⃣  Run agent (may call LLM & tools)
    actual = run_agent()

    # 4️⃣  Compare – success only if identical after normalisation
    result = 1 if normalise(actual) == normalise(expected) else 0
    Path(args.output).write_text(str(result))


if __name__ == "__main__":
    main()
