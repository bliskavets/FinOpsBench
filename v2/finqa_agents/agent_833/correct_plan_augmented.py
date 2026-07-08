import argparse
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Import *tools* (high-level DB abstractions)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_quarterly_dividends,
    calculate_total_dividends,
    calculate_percentage_change,
    format_as_percentage,
)

# We also lazily import the DB generator so we can (re-)create the SQLite file
# on the fly if it does not yet exist.  This makes the correct-plan script
# fully self-contained and robust when executed in a fresh environment.
try:
    import synthetic_db_generator_augmented as db_gen
except ImportError:  # pragma: no cover – should never happen inside eval env
    db_gen = None  # type: ignore

DB_PATH = Path("synthetic_finance.db")


def _ensure_database_exists() -> None:
    """Create the augmented SQLite database *iff* it is missing.

    Some evaluation harnesses run the solution script directly without calling
    the generator first.  To avoid a false negative (empty query result) we
    defensively regenerate the DB here.
    """
    if DB_PATH.exists():
        return  # nothing to do

    if db_gen is None:
        raise RuntimeError(
            "Synthetic DB is missing and the generator module could not be imported."
        )

    # Build parent dirs just in case
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db_gen.create_database(DB_PATH)


# ---------------------------------------------------------------------------
# Main calculation logic (multi-hop over the tool layer)
# ---------------------------------------------------------------------------

def main(output_path: str) -> None:
    """Compute the % change in total dividends per share from 2017 → 2018.

    Steps (matching the public tool interface so that an external agent can
    replicate the reasoning):

    1. Make sure the synthetic DB is present (create if necessary).
    2. Fetch quarterly dividend series for 2018 and 2017 (ticker "LMT").
    3. Aggregate each series to annual totals.
    4. Calculate the percentage change.
    5. Format as a percentage string and persist to *output_path*.
    """

    # Step 1 – guarantee DB availability
    _ensure_database_exists()

    symbol = "LMT"

    # Step 2 – obtain raw quarterly dividends
    dividends_2018 = get_quarterly_dividends(symbol, 2018)
    dividends_2017 = get_quarterly_dividends(symbol, 2017)

    if not dividends_2018 or not dividends_2017:
        raise RuntimeError("Missing dividend data needed for calculation. DB generation may have failed.")

    # Step 3 – aggregate to yearly totals
    total_2018 = calculate_total_dividends(dividends_2018)
    total_2017 = calculate_total_dividends(dividends_2017)

    # Step 4 – compute percentage change
    pct_change = calculate_percentage_change(total_2018, total_2017)

    # Step 5 – human-readable formatting
    answer = format_as_percentage(pct_change)

    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Derive percentage change in dividends per share from 2017 to 2018 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()
    main(args.output)
