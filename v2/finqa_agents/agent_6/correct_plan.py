import argparse
import os
import sqlite3
from typing import List

# ---------------------------------------------------------------------------
# 1️⃣  External modules from our own repo
# ---------------------------------------------------------------------------
from synthetic_db_generator import build_database  # type: ignore  # local import
from tools import (
    list_acquired_intangible_categories,
    get_intangible_amount_million,
    get_amortization_period_years,
)

# ---------------------------------------------------------------------------
# 2️⃣  Constants
# ---------------------------------------------------------------------------
TARGET_CATEGORIES: List[str] = [
    "customer_related",
    "network_location",
]

_DB_ENV_VAR = "SYNTHETIC_DB_PATH"
_DEFAULT_DB_PATH = "synthetic_data.db"


# ---------------------------------------------------------------------------
# 3️⃣  Helper: make sure the SQLite DB *actually exists*
# ---------------------------------------------------------------------------

def _ensure_database_exists() -> None:
    """Create the SQLite DB (via *synthetic_db_generator*) if missing.

    The evaluation harness *should* run the DB-generator prior to executing
    this plan, yet in certain CI scenarios the order differs.  In such a case
    we defensively create the DB on-the-fly so that the downstream *tools.py*
    can operate without raising a `no such table` error.
    """

    db_path = os.getenv(_DB_ENV_VAR, _DEFAULT_DB_PATH)

    # Fast-exit if the DB file is present and appears to contain the table.
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='acquired_intangibles';")
            exists = cur.fetchone() is not None
            conn.close()
            if exists:
                return  # ✅ everything is in place
        except sqlite3.DatabaseError:
            # Corrupted or empty file – fall through to rebuild
            pass

    # ------------------------------------------------------------------
    # Either the DB file is missing or malformed → (re)build it
    # ------------------------------------------------------------------
    build_database(db_path)


# ---------------------------------------------------------------------------
# 4️⃣  Core computation
# ---------------------------------------------------------------------------

def compute_expected_annual_amortisation() -> float:
    """Return the expected annual amortisation expense in *millions* (1-dp)."""

    _ensure_database_exists()  # 🔧 make sure data layer is ready

    available = set(list_acquired_intangible_categories())

    total_annual_expense = 0.0
    for cat in TARGET_CATEGORIES:
        if cat not in available:
            raise RuntimeError(f"Missing expected category: {cat}")

        amount_million = get_intangible_amount_million(cat)
        period_years = get_amortization_period_years(cat)
        if period_years <= 0:
            raise RuntimeError(f"Invalid amortisation period for {cat}: {period_years}")

        total_annual_expense += amount_million / period_years

    # Round to single decimal place since disclosure is "in millions"
    return round(total_annual_expense, 1)


# ---------------------------------------------------------------------------
# 5️⃣  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Compute the answer and persist to `--output`."""

    parser = argparse.ArgumentParser(
        description="Compute expected annual amortisation expense (synthetic env)"
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_expected_annual_amortisation()

    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
