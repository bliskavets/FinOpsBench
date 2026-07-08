import argparse
import os

# ---------------------------------------------------------------------------
# Ensure the augmented SQLite database **exists and is populated** before we
# try to query it through the tool layer.  Creating the DB is idempotent, so
# we can invoke the generator every time without worrying about duplicates.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_db
from tools_augmented import (
    list_quarters_for_year,
    get_quarterly_gain_and_loss_days,
)

DB_PATH = "synthetic_finance.db"


def _ensure_database():
    """Create the augmented synthetic DB if it is missing."""
    # If the file does not exist *or* is empty (< 1 KB) regenerate it.
    if (not os.path.exists(DB_PATH)) or os.path.getsize(DB_PATH) < 1024:
        create_augmented_db(DB_PATH)


def compute_gain_minus_loss(year: int) -> int:
    """Compute (gain_days – loss_days) for *year* using the *quarter-level* tools."""

    quarters = list_quarters_for_year(year)
    if not quarters:
        raise ValueError(f"No quarterly data available for year {year}.")

    total_gain, total_loss = 0, 0
    for q in quarters:
        gain_q, loss_q = get_quarterly_gain_and_loss_days(year, q)
        total_gain += gain_q
        total_loss += loss_q

    return total_gain - total_loss


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – compute excess of gain days over loss days for a given year."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    parser.add_argument("--year", type=int, default=2009, help="Calendar year to analyse (default: 2009)")
    args = parser.parse_args()

    # Ensure DB is present
    _ensure_database()

    # Perform calculation via tools
    difference = compute_gain_minus_loss(args.year)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()
