import argparse
from tools import (
    list_years_with_additions,
    get_additions_amount_for_year,
    compute_percentage_increase,
)


def format_percentage(value: float) -> str:
    """Format the float as a percentage string with exactly two decimals and a % sign.

    The expected report style in the scenario omits any leading zero for values
    between 0 and 1, therefore we strip a potential leading '0'.
    """
    formatted = f"{value:.2f}%"
    # Remove a leading zero such as "0.75%" -> ".75%" only if the number is between 0 and 1.
    if formatted.startswith("0") and formatted[1].isdigit():
        formatted = formatted[1:]
    return formatted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Discover which fiscal years are available in the database.
    # ------------------------------------------------------------------
    years = list_years_with_additions()
    if 2004 not in years or 2005 not in years:
        raise ValueError("Required years 2004 and 2005 are missing from the database")

    # ------------------------------------------------------------------
    # Step-2: Retrieve the actual additions amounts for each year.
    # ------------------------------------------------------------------
    additions_2004 = get_additions_amount_for_year(2004)
    additions_2005 = get_additions_amount_for_year(2005)

    # ------------------------------------------------------------------
    # Step-3: Compute the percentual increase (truncated to 2 decimals).
    # ------------------------------------------------------------------
    pct_increase = compute_percentage_increase(additions_2004, additions_2005)

    # ------------------------------------------------------------------
    # Step-4: Format the result exactly as expected (e.g., "1.33%").
    # ------------------------------------------------------------------
    answer = format_percentage(pct_increase)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
