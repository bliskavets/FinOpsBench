import argparse
import os
import sqlite3
import sys

from tools_augmented import (
    get_category_id_by_alias,
    get_membership_value,
    calculate_percentage,
)

DB_PATH = "synthetic_finance.db"
YEAR = 2007  # disclosure year embedded in the synthetic data
SEGMENT = "commercial_medical"


def _needs_regeneration(db_path: str) -> bool:
    """Return *True* if the on-disk database is missing **augmented** schema."""
    if not os.path.exists(db_path):
        return True

    try:
        with sqlite3.connect(db_path) as conn:
            cur = conn.execute("PRAGMA table_info(membership_stats);")
            columns = [row[1] for row in cur.fetchall()]
            # The augmented schema *must* contain a 'category_id' column.
            return "category_id" not in columns
    except sqlite3.DatabaseError:
        # Corrupted / unreadable file – best to rebuild.
        return True


def _regenerate_augmented_db(db_path: str) -> None:
    """Invoke *synthetic_db_generator_augmented.py* to rebuild the DB in-place."""
    import synthetic_db_generator_augmented as gen

    # Preserve the original argv so that downstream code is unaffected.
    old_argv = sys.argv.copy()
    try:
        # Spoof argv so that `argparse` inside the generator picks up defaults.
        sys.argv = ["synthetic_db_generator_augmented", "--output", db_path]
        gen.main()
    finally:
        sys.argv = old_argv


def ensure_augmented_db() -> None:
    """Guarantee that *synthetic_finance.db* contains the expected schema."""
    if _needs_regeneration(DB_PATH):
        _regenerate_augmented_db(DB_PATH)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute fully-insured percentage within smart plans (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 0️⃣  Make sure the augmented database is present & up-to-date.
    # ------------------------------------------------------------------
    ensure_augmented_db()

    # ------------------------------------------------------------------
    # 1️⃣  Resolve business alias → category_id
    # ------------------------------------------------------------------
    category_id = get_category_id_by_alias("smart")
    if category_id is None:
        raise RuntimeError("Alias 'smart' could not be resolved to a category_id.")

    # ------------------------------------------------------------------
    # 2️⃣  Extract membership figures from the DB via helper tools
    # ------------------------------------------------------------------
    fully_insured = get_membership_value(category_id, "fully_insured", YEAR, SEGMENT)
    total_members = get_membership_value(category_id, "total_commercial_medical", YEAR, SEGMENT)

    if fully_insured is None or total_members is None:
        raise RuntimeError("Required membership figures are missing in the database.")

    # ------------------------------------------------------------------
    # 3️⃣  Compute the requested percentage
    # ------------------------------------------------------------------
    percentage = calculate_percentage(fully_insured, total_members, decimals=2)
    answer = f"{percentage}%"

    # ------------------------------------------------------------------
    # 4️⃣  Persist answer so the evaluation harness can pick it up
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
