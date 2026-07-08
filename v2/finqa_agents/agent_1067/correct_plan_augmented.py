import argparse
import sqlite3
import sys
from pathlib import Path
import runpy

from tools_augmented import (
    get_division_id,
    get_metric_id,
    get_financial_value,
    compute_percentage,
    round_to_whole,
    format_as_percentage_string,
    _DB_PATH,  # internal constant published by the tool-module
)

# ---------------------------------------------------------------------------
# CONSTANTS – make any business assumptions explicit, not magic strings.
# ---------------------------------------------------------------------------
TARGET_DIVISION = "Local Consumer Lending"
METRIC_NET_INTEREST = "net_interest_revenue"
METRIC_TOTAL_REV_NET_INT = "total_revenues_net_interest_expense"
TARGET_YEAR = 2010


# ---------------------------------------------------------------------------
# Helper: make sure we have the *augmented* DB schema available.
# ---------------------------------------------------------------------------

def _db_has_augmented_schema(db_path: str) -> bool:
    """Return *True* iff `financials` table has the augmented columns."""
    if not Path(db_path).exists():
        return False
    try:
        conn = sqlite3.connect(db_path)
        cols = [row[1] for row in conn.execute("PRAGMA table_info(financials);").fetchall()]
        conn.close()
        return {"division_id", "metric_id", "year", "value"}.issubset(set(cols))
    except sqlite3.DatabaseError:
        return False


def _ensure_augmented_db(db_path: str) -> None:
    """Create (or replace) the SQLite file so it contains the augmented schema."""
    if _db_has_augmented_schema(db_path):
        return  # nothing to do

    # Dynamically execute the generator's CLI entry-point with default args.
    import synthetic_db_generator_augmented as generator

    saved_argv = sys.argv[:]  # preserve caller's CLI context
    try:
        sys.argv = ["synthetic_db_generator_augmented.py"]  # no CLI args → defaults
        runpy.run_module(generator.__name__, run_name="__main__")
    finally:
        sys.argv = saved_argv


# ---------------------------------------------------------------------------
# Core business logic
# ---------------------------------------------------------------------------

def derive_answer() -> str:
    """Follow the multi-step tool-based plan to compute the required percentage."""
    # Ensure database is present & in the expected augmented shape.
    _ensure_augmented_db(_DB_PATH)

    # 1) Resolve human-readable labels into surrogate IDs.
    division_id = get_division_id(TARGET_DIVISION)
    nir_metric_id = get_metric_id(METRIC_NET_INTEREST)
    total_rev_metric_id = get_metric_id(METRIC_TOTAL_REV_NET_INT)

    # 2) Pull the 2010 numeric values.
    net_interest_2010 = get_financial_value(division_id, nir_metric_id, TARGET_YEAR)
    total_rev_net_int_2010 = get_financial_value(division_id, total_rev_metric_id, TARGET_YEAR)

    # 3) Compute raw percentage.
    pct = compute_percentage(net_interest_2010, total_rev_net_int_2010)

    # 4) Round & pretty-print.
    pct_rounded = round_to_whole(pct)
    return format_as_percentage_string(pct_rounded)


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – one-liner description unnecessary
    parser = argparse.ArgumentParser(
        description="Compute the requested financial percentage using augmented tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the final answer string (e.g., '87%') will be written.",
    )
    args = parser.parse_args()

    answer = derive_answer()

    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
