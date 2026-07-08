import argparse
from pathlib import Path

# Import the high-level tools that wrap access to the synthetic database.
from tools import (
    list_contribution_years,
    get_contribution_amount,
    compute_percentage_increase,
)

def main():
    """Derive the answer using only the public tools interface."""
    parser = argparse.ArgumentParser(
        description=(
            "Compute the 2013 vs 2012 percentage increase in cash contributions "
            "to funded plans & benefit payments for unfunded plans."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    # 1. Discover which years are present in the database.
    years = list_contribution_years()
    if 2013 not in years or 2012 not in years:
        raise ValueError(
            "Expected contribution figures for both 2012 and 2013 to be present in the DB."
        )

    # 2. Fetch the monetary amounts for the two years of interest.
    amount_2013 = get_contribution_amount(2013)
    amount_2012 = get_contribution_amount(2012)

    # 3. Compute the % increase from 2012 → 2013.
    pct_increase = compute_percentage_increase(amount_2013, amount_2012)

    # 4. Format as requested and write out.
    answer = f"{pct_increase}%"
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
