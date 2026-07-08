import argparse
from tools import (
    get_current_reporting_year,
    get_operating_lease_obligation,
    get_total_operating_lease_obligations,
)


def compute_percentage(current_amount: float, total_amount: float) -> int:
    """Helper to compute the percentage as an integer rounded to the nearest whole percent."""
    if total_amount == 0:
        raise ValueError("Total amount cannot be zero when computing percentage.")
    return round((current_amount / total_amount) * 100)


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of operating leases that are currently due.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # Step 1: Discover which reporting year in the table corresponds to the "currently due" bucket.
    current_year = get_current_reporting_year()

    # Step 2: Look up the obligation amount for that year.
    current_due_amount = get_operating_lease_obligation(current_year)

    # Step 3: Retrieve the aggregate total operating lease obligations.
    total_obligations = get_total_operating_lease_obligations()

    # Step 4: Compute the percentage.
    percentage_due_now = compute_percentage(current_due_amount, total_obligations)

    # Step 5: Format as a percentage string.
    answer = f"{percentage_due_now}%"

    # Persist result to the required output file.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()