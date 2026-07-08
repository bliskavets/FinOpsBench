import argparse
from pathlib import Path

# Import the tools made available to the agent/environment
from tools import (
    list_goodwill_balance_years,
    fetch_goodwill_balance_by_year,
    compute_percentage_change,
)


def main():
    """Compute the percentage change in the carrying value of goodwill
    between 2012 and 2013 using only the public tools provided.
    The pipeline deliberately performs the reasoning in multiple hops:
        1. Discover what years are available in the database.
        2. Retrieve the goodwill balances for the two target years (2012 & 2013).
        3. Calculate the percentage change with the helper tool.
        4. Format the result as a percentage string (with sign if negative).
    """

    # ------------------------------------------------------------------
    # 1) Discover available years so that the code does not hard-code them.
    # ------------------------------------------------------------------
    available_years = list_goodwill_balance_years()

    # We expect 2012 and 2013 to be among them; verify and obtain the values.
    if 2012 not in available_years or 2013 not in available_years:
        raise RuntimeError(
            "The required years 2012 and 2013 are missing from the goodwill balance data."
        )

    # ------------------------------------------------------------------
    # 2) Fetch goodwill carrying values for the two years.
    # ------------------------------------------------------------------
    balance_2012 = fetch_goodwill_balance_by_year(2012)
    balance_2013 = fetch_goodwill_balance_by_year(2013)

    # ------------------------------------------------------------------
    # 3) Compute the percentage change (rounded to the nearest whole percent).
    # ------------------------------------------------------------------
    pct_change = compute_percentage_change(balance_2012, balance_2013)

    # ------------------------------------------------------------------
    # 4) Format the answer exactly as expected (e.g., "-7%")
    # ------------------------------------------------------------------
    answer = f"{pct_change}%"

    # Handle CLI arg for output path.
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True, help="Path to write the answer")
    args = parser.parse_args()

    args.output.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
