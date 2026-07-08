import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# We first make sure the *augmented* schema/data exist in the SQLite file.
# Instead of invoking the CLI of `synthetic_db_generator_augmented` (which would
# parse our CLI arguments and crash), we directly call its helper functions.
# -----------------------------------------------------------------------------

from synthetic_db_generator_augmented import _create_tables as _aug_create_tables  # type: ignore
from synthetic_db_generator_augmented import _seed_reference_data as _aug_seed_data  # type: ignore


_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _ensure_augmented_db():
    """Create / upgrade the SQLite DB so that augmented tools can work."""
    # Create parent directory just in case
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Connect *writable*, run the same helpers that the CLI version would run.
    with sqlite3.connect(_DB_PATH) as conn:
        _aug_create_tables(conn)
        _aug_seed_data(conn)


# -----------------------------------------------------------------------------
# After the DB is guaranteed to be in the expected shape, we can safely import
# the *augmented* toolset that opens the DB in read-only mode.
# -----------------------------------------------------------------------------

_ensure_augmented_db()

from tools_augmented import (  # noqa: E402  – import after DB ready
    list_segment_aliases,
    get_available_years_for_segment,
    get_balance_value,
    convert_unit,
    calculate_percentage_change,
    format_as_percentage,
)

# -----------------------------------------------------------------------------
# MAIN LOGIC – identical to the previous version but now robust.
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute percentage decrease for CMG (2007→2009).")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1) Pick any non-canonical alias for CMG to exercise the resolver logic.
    alias_map = list_segment_aliases()  # alias -> canonical name
    cmg_alias = next((a for a, c in alias_map.items() if c == "CMG" and a.lower() != "cmg"), "CMG")

    # 2) Ensure that the required years exist for goodwill balances.
    required_years = {2007, 2009}
    available_years = set(get_available_years_for_segment(cmg_alias, balance_type="goodwill"))
    if not required_years.issubset(available_years):
        missing = required_years - available_years
        raise RuntimeError(f"Missing goodwill data for years: {sorted(missing)} (segment {cmg_alias})")

    # 3) Fetch goodwill balances for the two years (amount, unit).
    amt_2007_raw, unit_2007 = get_balance_value(cmg_alias, 2007, "goodwill")
    amt_2009_raw, unit_2009 = get_balance_value(cmg_alias, 2009, "goodwill")

    # 4) Convert both values to *millions* so they are comparable.
    amt_2007 = convert_unit(amt_2007_raw, unit_2007, to_unit="millions")
    amt_2009 = convert_unit(amt_2009_raw, unit_2009, to_unit="millions")

    # 5) Calculate percentage decrease from 2007 → 2009.
    pct_decrease = calculate_percentage_change(amt_2007, amt_2009)

    # 6) Format nicely (two decimals).
    answer_str = format_as_percentage(pct_decrease, decimals=2)  # expected "1.47%"

    # 7) Persist answer.
    Path(args.output).write_text(answer_str)


if __name__ == "__main__":
    main()
