import argparse
import os
import sqlite3
from typing import List

# ---------------------------------------------------------------------------
# Local package imports (synthetic env)
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database  # type: ignore
from tools_augmented import (
    list_all_intangible_categories,
    get_total_amount_for_category,
    get_max_amortisation_period_for_category,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
TARGET_CATEGORIES: List[str] = [
    "customer_related",
    "network_location",
]

_DB_ENV_VAR = "SYNTHETIC_DB_PATH"
_DEFAULT_DB_PATH = "synthetic_data_augmented.db"

# ---------------------------------------------------------------------------
# Helper – ensure DB exists (creates on-the-fly if absent)
# ---------------------------------------------------------------------------

def _ensure_database_exists() -> None:
    """Make sure the augmented SQLite DB is present and usable."""
    db_path = os.getenv(_DB_ENV_VAR, _DEFAULT_DB_PATH)

    if os.path.exists(db_path):
        # quick sanity check – does required table exist?
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='intangibles';"
            )
            if cur.fetchone() is not None:
                conn.close()
                return  # DB looks fine
            conn.close()
        except sqlite3.DatabaseError:
            # corrupted file – fall through to rebuild
            pass

    # (Re)create database deterministically
    build_database(db_path)


# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def compute_expected_annual_amortisation() -> float:
    """Return expected annual amortisation expense (millions, 1-dp)."""
    _ensure_database_exists()

    available = set(list_all_intangible_categories())
    missing = [c for c in TARGET_CATEGORIES if c not in available]
    if missing:
        raise RuntimeError(f"Missing categories in DB: {', '.join(missing)}")

    total_annual = 0.0
    for cat in TARGET_CATEGORIES:
        amount = get_total_amount_for_category(cat)  # in millions
        period = get_max_amortisation_period_for_category(cat)
        if period <= 0:
            raise RuntimeError(f"Invalid amortisation period for {cat}: {period}")
        total_annual += amount / period

    # disclosure asks for one decimal place
    return round(total_annual, 1)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute expected annual amortisation expense (augmented env)"
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = compute_expected_annual_amortisation()

    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
