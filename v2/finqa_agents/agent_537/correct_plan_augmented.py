import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Make sure the *augmented* database with the **correct schema** is present.
# If the file does not exist *or* contains an outdated schema, we recreate it
# by (re-)running the helper routines from `synthetic_db_generator_augmented`.
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance_augmented.db"

# We *import* (not execute via subprocess) the generator so we can call its
# internal helpers directly.
from synthetic_db_generator_augmented import create_schema, populate_data


def _ensure_fresh_augmented_db() -> None:
    """Create (or refresh) the augmented SQLite DB so that all required tables
    are guaranteed to exist.

    We always run `create_schema()` which itself drops any conflicting legacy
    tables before creating the expected ones.  Afterwards we repopulate the
    core dataset that is needed to answer the target question.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool imports – after the DB is guaranteed to be in a consistent state.
# ---------------------------------------------------------------------------

from tools_augmented import (
    resolve_alias_to_official,
    calculate_difference_between_official,
)


def main() -> None:  # noqa: D401
    """Determine whether Apple out-performed the S&P IT Index in 2014.

    Multi-hop reasoning plan (mirrors what a competent agent should do):
        1. Make sure the database with the augmented schema/data exists.
        2. Resolve the colloquial aliases found in the question to their
           canonical *official* names via `resolve_alias_to_official()`.
        3. Compute the numerical difference for 2014 using
           `calculate_difference_between_official()`.
        4. Translate the sign of the difference into the required
           "yes" / "no" answer string and persist it.
    """

    parser = argparse.ArgumentParser(
        description="Solve: Did Apple outperform the S&P Information Technology Index in 2014? (Augmented setup)"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Ensure DB correctness / availability.
    # ------------------------------------------------------------------
    _ensure_fresh_augmented_db()

    # ------------------------------------------------------------------
    # 2️⃣  Alias → official name resolution (first hop).
    # ------------------------------------------------------------------
    apple_official = resolve_alias_to_official("apple inc .")
    it_index_official = resolve_alias_to_official("s&p information technology index")

    # ------------------------------------------------------------------
    # 3️⃣  Numeric comparison via dedicated helper (second hop).
    # ------------------------------------------------------------------
    diff_2014 = calculate_difference_between_official(
        apple_official, it_index_official, 2014
    )

    # Positive diff ⇒ Apple > Index.
    answer = "yes" if diff_2014 > 0 else "no"

    # ------------------------------------------------------------------
    # 4️⃣  Persist result.
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
