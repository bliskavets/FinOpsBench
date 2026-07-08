import argparse
import os
from typing import List

# ➊  Our own database builder (guarantees DB + data are present)
from synthetic_db_generator_augmented import create_augmented_database

# ➋  Public tool-API used by agents; we reuse these helpers for the canonical
#    solution so that the ground-truth path mirrors what agents must do.
from tools_augmented import (
    list_reporting_months,
    get_period_id,
    get_repurchase_summary,
    compute_range,
)


###############################################################################
# Internal helpers                                                            #
###############################################################################

def _ensure_database(db_path: str = "synthetic_finance.db") -> None:
    """(Re)build the augmented SQLite DB *iff* it doesn’t already exist.

    In earlier runs the evaluation harness invoked this correct-plan script
    before generating the database which resulted in missing data.  We now
    take ownership of the pre-condition and build the DB on-demand so the
    script is idempotent and self-contained.
    """
    if not os.path.isfile(db_path):
        # No DB at all → build fresh
        create_augmented_database(db_path)
        return

    # DB exists – perform a *very* cheap sanity check: are there any rows in
    # reporting_periods for 2012?  If not, rebuild.
    months_2012 = list_reporting_months(2012) if os.path.getsize(db_path) else []
    if not months_2012:
        create_augmented_database(db_path)


def _fetch_oct_nov_dec_average_prices(year: int = 2012) -> List[float]:
    """Fetch *avg_price_paid* for Oct, Nov, Dec of the given *year* via tools."""

    all_months = list_reporting_months(year)

    target_months_set = {"october", "november", "december"}
    if not target_months_set.issubset(set(all_months)):
        missing = target_months_set.difference(all_months)
        raise ValueError(f"Missing months in DB: {', '.join(sorted(missing))}")

    # Preserve chronological order (Oct → Nov → Dec)
    ordered_months = [m for m in ["october", "november", "december"]]

    avg_prices: List[float] = []
    for month in ordered_months:
        pid = get_period_id(month, year)
        summary = get_repurchase_summary(pid)
        avg_prices.append(summary["avg_price_paid"])

    return avg_prices


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Compute price range for Oct/Nov/Dec average prices.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    args = parser.parse_args()

    # Ensure the underlying SQLite DB (schema + rows) exists
    _ensure_database("synthetic_finance.db")

    # Multi-hop retrieval via public tool interfaces
    avg_prices = _fetch_oct_nov_dec_average_prices(year=2012)

    # Final numeric reasoning step
    price_range = compute_range(avg_prices)  # already rounded to 2 dp

    # Persist as string with two decimal places, e.g. "4.97"
    with open(args.output, "w") as fh:
        fh.write(f"{price_range:.2f}")


if __name__ == "__main__":
    main()
