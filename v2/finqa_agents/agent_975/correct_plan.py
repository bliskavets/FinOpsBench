import argparse

# Import the high-level helper functions ("tools") that an agent would also
# have access to.  The *ground-truth* script must solve the task **only** via
# those tools – no direct SQL or hard-coded constants beyond the period label.
from tools import (
    list_available_periods,
    get_total_shares_for_period,
    get_average_price_for_period,
)


def compute_october_2018_repurchase_cost() -> int:
    """Return the *total dollar amount* spent on share repurchases in October
    2018.  The calculation deliberately mirrors what an agent should do:

    1. Discover which periods exist (optional – shown here for completeness).
    2. Retrieve the total number of shares repurchased in the relevant month.
    3. Retrieve the average price paid per share for that month.
    4. Multiply the two figures and truncate to an integer number of dollars
       (this matches the convention used in SEC filings where fractional
       dollars are omitted).
    """

    # 1️⃣  Ensure the period we need is actually present in the data ---------
    period_label = "October 2018"
    available_periods = list_available_periods()
    if period_label not in available_periods:
        raise ValueError(f"Expected period '{period_label}' not found in DB")

    # 2️⃣  Pull the individual data points via the tooling ------------------
    total_shares = get_total_shares_for_period(period_label)       # → 1,360,987
    avg_price_usd = get_average_price_for_period(period_label)     # → 66.34

    # 3️⃣  Compute the outflow (truncate to whole USD) ----------------------
    total_cost_usd = int(total_shares * avg_price_usd)  # 90,287,877.58 → 90,287,877
    return total_cost_usd


def main():
    parser = argparse.ArgumentParser(
        description="Compute the October 2018 share-repurchase cash outflow"
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    answer = compute_october_2018_repurchase_cost()

    # Persist the answer so the evaluation harness can read it
    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
