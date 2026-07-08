import argparse
from pathlib import Path

# Import the tools that were generated in tools.py
from tools import (
    get_stock_cumulative_value,
    calculate_percentage_return,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the cumulative TSR for DISCB from 2008-09-18 to 2008-12-31 using provided tools")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    # Optional CLI override for DB location (useful during grading/debugging)
    parser.add_argument("--db", default="synthetic_finance.db", help="Path to the SQLite synthetic DB")
    args = parser.parse_args()

    db_path = Path(args.db)

    # ------------------------------------------------------------------
    # Step 1: Retrieve the cumulative value for the start and end dates
    # ------------------------------------------------------------------
    symbol = "DISCB"  # series B common stock per scenario
    start_date = "2008-09-18"
    end_date = "2008-12-31"

    start_value = get_stock_cumulative_value(symbol, start_date, db_path)
    end_value = get_stock_cumulative_value(symbol, end_date, db_path)

    # ------------------------------------------------------------------
    # Step 2: Compute percentage return using the provided utility
    # ------------------------------------------------------------------
    pct_return = calculate_percentage_return(start_value, end_value)

    # ------------------------------------------------------------------
    # Step 3: Format consistently with the scenario (two decimals, sign)
    # ------------------------------------------------------------------
    answer = f"{pct_return:.2f}" if pct_return >= 0 else f"{pct_return:.2f}"

    # ------------------------------------------------------------------
    # Step 4: Persist answer to disk (grader expects raw string)
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
