import argparse
from pathlib import Path

from tools import (
    get_investment_value,
    compute_percentage_return,
    format_as_percent,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute cumulative total shareholder return on Masco common stock for the five-year period ended 2010 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to save the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the required investment values via the database tools.
    # ------------------------------------------------------------------
    start_year = 2005  # reference year when the $100 investment was made
    end_year = 2010    # final year of interest

    start_value = get_investment_value("Masco", start_year)
    end_value = get_investment_value("Masco", end_year)

    # ------------------------------------------------------------------
    # 2. Compute the cumulative return over the period.
    # ------------------------------------------------------------------
    cumulative_return = compute_percentage_return(start_value, end_value)

    # ------------------------------------------------------------------
    # 3. Format the result as a human-readable percentage string.
    # ------------------------------------------------------------------
    answer = format_as_percent(cumulative_return, precision=2)

    # ------------------------------------------------------------------
    # 4. Persist the answer for automated evaluation.
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(answer)


if __name__ == "__main__":
    main()
