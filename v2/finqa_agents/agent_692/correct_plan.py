import argparse
from pathlib import Path
import sys

# Import the public tools that were defined in tools.py
from tools import (
    list_available_severance_years,
    get_severance_liability,
    calculate_ratio,
)


def derive_answer() -> str:
    """Follow the same reasoning a tool-using agent would employ to reach the answer.

    1. Inspect which fiscal years are available in the database.
    2. Fetch the accrued-liability figures for 2008 and 2007.
    3. Compute the ratio 2008 / 2007 rounded to two decimals.
    """

    # Step 1 – discover which years exist (demonstrates use of discovery tool)
    years_available = list_available_severance_years()
    if 2008 not in years_available or 2007 not in years_available:
        raise ValueError("Required fiscal years (2008 & 2007) are missing from the DB.")

    # Step 2 – retrieve individual liability numbers via the abstraction tool
    liability_2008 = get_severance_liability(2008)
    liability_2007 = get_severance_liability(2007)

    # Step 3 – compute the requested ratio using the helper tool
    return calculate_ratio(liability_2008, liability_2007, decimals=2)


def main():
    parser = argparse.ArgumentParser(description="Correct plan: ratio of accrued liabilities 2008/2007.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    try:
        answer = derive_answer()
    except Exception as exc:
        # In contest/test environment, propagate meaningful error information to stderr
        print(f"Error while computing answer: {exc}", file=sys.stderr)
        sys.exit(1)

    # Persist answer to requested location
    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()