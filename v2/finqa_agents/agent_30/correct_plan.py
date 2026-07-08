import argparse
from pathlib import Path

# Import the high-level tools that were exposed in tools.py
from tools import (
    list_available_years,
    get_trade_receivables_amount,
    calculate_percentage_change,
)

def main() -> str:
    """Build the correct answer using only the public tools.

    Steps
    -----
    1. Discover which fiscal years are available in the DB.
    2. Identify the most recent year (current) and the immediately
       preceding year (prior).  The question explicitly asks for the
       percentage change in *total trade receivables*, so the latest
       two years are relevant.
    3. Fetch the numerical amounts for both years.
    4. Compute the percentage change with the helper tool.
    5. Round to a single decimal place and append the "%" symbol to
       conform with the presentation in the sample answer.
    """

    years = list_available_years()
    if len(years) < 2:
        raise ValueError("Need at least two years of data to compute percentage change.")

    # Sort just in case the underlying DB does not guarantee order
    years_sorted = sorted(years)
    current_year = years_sorted[-1]
    prior_year = years_sorted[-2]

    current_value = get_trade_receivables_amount(current_year)
    prior_value = get_trade_receivables_amount(prior_year)

    pct_change_raw = calculate_percentage_change(current_value, prior_value)

    # The required answer format rounds to one decimal place.
    pct_change_rounded = round(pct_change_raw, 1)

    # Convert to string with percent sign.  Ensure that we preserve the minus
    # sign for negative changes.
    answer = f"{pct_change_rounded}%"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    result_str = main()

    output_path = Path(args.output)
    output_path.write_text(result_str + "\n", encoding="utf-8")
