import argparse
from pathlib import Path

# Import the abstractions that were purposely exposed as tools for the agent
from tools import (
    list_capital_lease_years,
    get_capital_lease_payment,
    get_category_percentage,
)

def compute_amount_related_to_locomotives() -> int:
    """Follow the multi-hop reasoning chain to arrive at the final answer.

    1. Discover every year bucket that has a disclosed capital-lease payment amount.
    2. Retrieve the disclosed amount for each bucket and aggregate (in millions).
    3. Retrieve the percentage of those payments that relates to locomotives.
    4. Multiply the aggregate total by the percentage and round to the nearest
       whole million, as the disclosure is stated in millions of dollars.
    """

    # Hop 1 – enumerate the available buckets
    year_buckets = list_capital_lease_years()

    # Hop 2 – get each payment amount and aggregate
    total_capital_lease_millions = 0.0
    for yr in year_buckets:
        payment = get_capital_lease_payment(yr)
        total_capital_lease_millions += payment

    # Hop 3 – fetch the locomotive-specific percentage
    loco_pct = get_category_percentage("locomotives")  # returns 94.0 for 94%

    # Hop 4 – compute dollar amount that relates to locomotives
    amount_related = round(total_capital_lease_millions * loco_pct / 100.0)

    return int(amount_related)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the amount of capital-lease payments related to locomotives (in millions)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer = compute_amount_related_to_locomotives()

    # Persist the answer as a simple string so that an external harness can compare it.
    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()