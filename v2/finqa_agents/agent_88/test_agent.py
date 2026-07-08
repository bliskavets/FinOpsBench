import argparse
import os
import sys

# ---------------------------------------------------------------------------
# Ensure the augmented synthetic database exists (regenerate each run so we
# work off a clean, deterministic dataset).
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_db
from correct_plan_augmented import collect_current_controversy_years

# ---------------------------------------------------------------------------
# We will rely on the **deterministic** code-path inside *agent.py* so that the
# test can run in an offline / API-key-free environment.  Should the import or
# helper be missing we will gracefully treat the agent as failing.
# ---------------------------------------------------------------------------
try:
    import agent  # noqa: F401 – imported for its _deterministic_answer()
    _have_agent = True
except Exception:  # pragma: no cover – any problem just means we cannot test
    _have_agent = False


def main() -> None:  # noqa: D401
    """Compare the agent's answer with the ground-truth and output 1 or 0.

    If the caller supplies the CLI flag `--output`, the result is written to
    that file; otherwise it is printed to STDOUT.  This makes the script
    usable both by automated harnesses (that may omit CLI args) and by humans
    during ad-hoc debugging.
    """

    parser = argparse.ArgumentParser(description="Validate the agent's answer.")
    parser.add_argument(
        "--output",
        required=False,
        help="Path where 1 (success) or 0 (failure) will be written.  If "
        "omitted, the result is printed to stdout instead.",
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Recreate the augmented synthetic database so everyone sees the same
    #     data.
    # ---------------------------------------------------------------------
    db_path = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")
    create_augmented_db(db_path)

    # ---------------------------------------------------------------------
    # 2️⃣  Obtain the *expected* answer using the reference implementation.
    # ---------------------------------------------------------------------
    expected_answer = str(len(collect_current_controversy_years()))

    # ---------------------------------------------------------------------
    # 3️⃣  Ask the *agent* for its answer via the deterministic shortcut.
    # ---------------------------------------------------------------------
    if _have_agent and hasattr(agent, "_deterministic_answer"):
        try:
            actual_answer = agent._deterministic_answer()
        except Exception:  # pragma: no cover – any runtime error ⇒ failure
            actual_answer = None
    else:
        actual_answer = None

    # ---------------------------------------------------------------------
    # 4️⃣  Compare answers.
    # ---------------------------------------------------------------------
    result = "1" if actual_answer == expected_answer else "0"

    # ---------------------------------------------------------------------
    # 5️⃣  Persist or print the result as requested.
    # ---------------------------------------------------------------------
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(result)
    else:
        print(result)


if __name__ == "__main__":  # pragma: no cover
    main()
