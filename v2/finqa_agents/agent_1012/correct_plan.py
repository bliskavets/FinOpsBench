import argparse
from pathlib import Path

# Import the tool layer (this is the ONLY way we access the DB)
from tools import (
    list_all_repurchasing_periods,
    get_periods_on_or_after,
    get_total_shares_for_period,
    get_total_shares_overall_2007,
    compute_percentage,
)


CUT_OFF_ISO_DATE = "2007-11-24"  # 11/24/07 expressed in ISO


def shares_purchased_on_or_after_cutoff() -> int:
    """Return the aggregate number of shares repurchased on or after the cut-off date.

    Steps (all via public tools):
        1. Identify every repurchase period that begins on/after 2007-11-24.
        2. For each such period, look-up its individual share count.
        3. Sum the individual counts.
    """
    # 1 – Which periods start on/after the cut-off?
    relevant_periods = get_periods_on_or_after(CUT_OFF_ISO_DATE)

    # 2 & 3 – Fetch shares for each period & total them
    total = 0
    for label in relevant_periods:
        total += get_total_shares_for_period(label)
    return total


def main():
    parser = argparse.ArgumentParser(description="Compute answer to Motorola repurchase percentage question.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # Gather the two numbers we need
    shares_after_cutoff = shares_purchased_on_or_after_cutoff()
    total_2007_shares = get_total_shares_overall_2007()

    # Compute formatted percentage (one decimal place, suffixed with '%')
    answer = compute_percentage(shares_after_cutoff, total_2007_shares, decimals=1)

    # Persist the answer
    out_path = Path(args.output)
    out_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
