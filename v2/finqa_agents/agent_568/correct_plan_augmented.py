import argparse
from pathlib import Path

# Import ONLY the public-facing tools from tools_augmented
from tools_augmented import (
    fetch_stock_id_by_symbol,
    fetch_cumulative_value_for_stock_id,
    calculate_percentage_return,
)


def main():
    """Compute the cumulative total shareholder return for DISCB
    between 2008-09-18 and 2008-12-31 using the *augmented* toolset.
    """
    parser = argparse.ArgumentParser(
        description="Correct reference plan (augmented) – computes the required answer using the official tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer string will be written.",
    )
    parser.add_argument(
        "--db",
        default="synthetic_finance.db",
        help="Path to the augmented SQLite database (optional).",
    )
    args = parser.parse_args()

    db_path = Path(args.db)

    # ------------------------------------------------------------------
    # STEP 1: Translate the human-readable ticker into an internal ID
    # ------------------------------------------------------------------
    symbol = "DISCB"  # Series B common stock
    discb_id = fetch_stock_id_by_symbol(symbol, db_path)

    # ------------------------------------------------------------------
    # STEP 2: Obtain cumulative TSR index values at start & end dates
    # ------------------------------------------------------------------
    start_date = "2008-09-18"
    end_date = "2008-12-31"

    start_val = fetch_cumulative_value_for_stock_id(discb_id, start_date, db_path)
    end_val = fetch_cumulative_value_for_stock_id(discb_id, end_date, db_path)

    # ------------------------------------------------------------------
    # STEP 3: Convert index values into percentage cumulative return
    # ------------------------------------------------------------------
    pct_return = calculate_percentage_return(start_val, end_val)

    # Format exactly as expected (two decimals, sign preserved)
    answer_str = f"{pct_return:.2f}"

    # ------------------------------------------------------------------
    # STEP 4: Persist answer (grader reads plain string)
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
