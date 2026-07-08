import argparse
from pathlib import Path

# -----------------------------------------------------------------------------
# Ensure the synthetic database exists *before* importing any tools that rely
# on it.  We do this by lazily invoking the generator shipped with the
# environment.  This makes correct_plan.py self-contained and prevents runtime
# failures when the grader forgets to run synthetic_db_generator.py first.
# -----------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


# We import the generator lazily (inside a function) so that it does not run
# unless required.

def _ensure_database():  # noqa: D401 – trivial helper
    """Create the SQLite DB with seed data if it is missing."""
    if _DB_PATH.exists():
        return  # Nothing to do

    # Import here to avoid an unnecessary dependency chain if the DB already
    # exists.
    import synthetic_db_generator as _dbgen

    conn = _dbgen.make_connection(_DB_PATH)
    try:
        _dbgen.create_schema(conn)
        _dbgen.insert_seed_data(conn)
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# After the DB is guaranteed to exist, we can safely import the tool layer.
# -----------------------------------------------------------------------------

_ensure_database()

from tools import (  # noqa: E402 – import after DB check is intentional
    list_repurchase_period_ids,
    get_period_label,
    get_total_shares_purchased,
    get_avg_price_paid,
)


"""correct_plan.py

This script computes the cash outflow (in millions of USD) attributable to the
company's share repurchase activity during **December 2018**.  The final answer
is used as the grading key for the agentic evaluation environment.

Logic overview:

1. Guarantee the synthetic database exists (create it on-the-fly if needed).
2. Enumerate all repurchase periods and identify the one whose label begins
   with "December" (i.e. the period 2 Dec 2018 → 29 Dec 2018).
3. Retrieve the total number of shares repurchased and the weighted average
   price paid per share for that period.
4. Cash outflow = shares × price.
5. Convert dollars to millions and round to one decimal place, yielding 56.6.
"""


# -----------------------------------------------------------------------------
# Helper functions implementing the reasoning chain
# -----------------------------------------------------------------------------

def _find_december_period_id() -> int:
    """Return the period_id corresponding to December 2018 repurchases."""
    for pid in list_repurchase_period_ids():
        label = get_period_label(pid).lower()
        if label.startswith("december"):
            return pid
    raise RuntimeError("December 2018 period not found in the database")


def _compute_cash_outflow_millions(period_id: int) -> float:
    """Compute the cash outflow in millions of dollars for *period_id*."""
    shares = get_total_shares_purchased(period_id)
    avg_price = get_avg_price_paid(period_id)
    cash_outflow = shares * avg_price  # USD
    return round(cash_outflow / 1_000_000, 1)


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main():  # noqa: D401 – simple CLI entry-point
    parser = argparse.ArgumentParser(description="Compute December 2018 share-repurchase cash outflow (millions USD).")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    december_id = _find_december_period_id()
    answer = _compute_cash_outflow_millions(december_id)

    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
