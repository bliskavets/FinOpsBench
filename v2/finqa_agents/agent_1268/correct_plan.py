import argparse
from tools import (
    list_available_investment_years,
    get_equity_investment_amount,
    compute_difference,
)


def main():
    """Derive the net change in the carrying amount of minority cost-method
    equity investments in non-publicly traded securities between the two fiscal
    years available in the synthetic database.

    Steps
    -----
    1. Discover which fiscal years are present using the discovery tool
       `list_available_investment_years()`.
    2. Identify the older and newer year (min / max).
    3. Fetch the carrying amount for each year with
       `get_equity_investment_amount(year)`.
    4. Compute the net change (newer − older) with `compute_difference()`.
    5. Persist the result to the file path provided via the --output argument.
    """

    parser = argparse.ArgumentParser(
        description="Compute the net change in equity investments using tools.")
    parser.add_argument(
        "--output", required=True, help="Path where the resulting answer will be written"
    )
    args = parser.parse_args()

    # 1. Discover years
    years = list_available_investment_years()
    if len(years) < 2:
        raise RuntimeError(
            "Expected at least two fiscal years in the database to compute a net change."
        )

    # 2. Determine chronological order
    older_year = min(years)
    newer_year = max(years)

    # 3. Pull amounts for each year
    older_amount = get_equity_investment_amount(older_year)
    newer_amount = get_equity_investment_amount(newer_year)

    # 4. Compute net change (newer − older)
    net_change = compute_difference(newer_amount, older_amount)

    # 5. Write answer
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
