import argparse
import os

# -----------------------------------------------------------------------------
# Ensure the *augmented* SQLite database exists before we invoke any read-only
# tools.  We build it on-the-fly if the file is missing or empty.
# -----------------------------------------------------------------------------
from synthetic_db_generator_augmented import main as _build_augmented_db

from tools_augmented import (
    DB_PATH,
    fetch_previous_year,
    fetch_aro_ending_balance,
    compute_difference,
    compute_percent_of_base,
    format_percentage,
)


def _ensure_augmented_db() -> None:
    """Create the augmented DB unless it already exists and is non-empty."""
    if (not os.path.exists(DB_PATH)) or os.path.getsize(DB_PATH) == 0:
        _build_augmented_db(DB_PATH)


def _solve_question() -> str:
    """Follow the multi-hop reasoning chain to compute the required percentage."""
    # 1️⃣  Determine the fiscal year that precedes 2007
    baseline_year = fetch_previous_year(2007)  # → 2006

    # 2️⃣  Pull the ending ARO balances for both years
    bal_2007 = fetch_aro_ending_balance(2007)
    bal_2006 = fetch_aro_ending_balance(baseline_year)

    # 3️⃣  Compute absolute Δ and translate into % of the base year
    delta_mil = compute_difference(bal_2007, bal_2006)
    pct_change = compute_percent_of_base(delta_mil, bal_2006)

    # 4️⃣  Format as human-readable percentage (one decimal place)
    return format_percentage(pct_change, decimals=1)


def main(output_path: str) -> None:
    _ensure_augmented_db()
    answer = _solve_question()

    with open(output_path, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser("Compute the % increase in ARO from 2006 to 2007 using the augmented tool chain.")
    parser.add_argument("--output", required=True, help="Destination file for the answer string.")
    args = parser.parse_args()

    main(args.output)