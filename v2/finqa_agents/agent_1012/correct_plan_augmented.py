import argparse
from pathlib import Path

# Import ONLY the public tool layer – this is the same interface an autonomous
# agent will have to rely upon.  No direct SQL allowed.
from tools_augmented import (
    get_issuer_id_by_name,
    list_repurchase_periods_for_issuer_and_year,
    filter_period_ids_starting_on_or_after,
    get_total_shares_in_period,
    get_yearly_total_shares_for_issuer,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# Parameters that define the task
# ---------------------------------------------------------------------------
COMPANY_NAME = "Motorola"
YEAR_OF_INTEREST = 2007
CUTOFF_ISO_DATE = "2007-11-24"  # Expressed in ISO format so lexical compare works

# ---------------------------------------------------------------------------
# Helper logic (uses only tools, no hidden DB access)
# ---------------------------------------------------------------------------

def shares_purchased_after_cutoff() -> int:
    """Aggregate the shares Motorola repurchased **on or after** 2007-11-24.

    Plan (all steps via public tools):
        1. Resolve Motorola's issuer_id.
        2. Enumerate every 2007 repurchase period for that issuer.
        3. Keep the period_ids whose *start_date* ≥ cut-off.
        4. Sum the shares across those periods.
    """
    # Step 1 – issuer lookup
    issuer_id = get_issuer_id_by_name(COMPANY_NAME)

    # Step 2 – all 2007 periods
    periods = list_repurchase_periods_for_issuer_and_year(issuer_id, YEAR_OF_INTEREST)

    # Step 3 – filter by start date
    period_ids_after = filter_period_ids_starting_on_or_after(periods, CUTOFF_ISO_DATE)

    # Step 4 – sum shares across the filtered periods
    total = 0
    for pid in period_ids_after:
        total += get_total_shares_in_period(pid)
    return total


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of 2007 Motorola share repurchases that occurred on/after 11/24/07 using only the augmented tools layer.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # Gather the two inputs needed for the percentage calculation
    issuer_id = get_issuer_id_by_name(COMPANY_NAME)
    total_2007_shares = get_yearly_total_shares_for_issuer(issuer_id, YEAR_OF_INTEREST)
    shares_after_cutoff = shares_purchased_after_cutoff()

    # Compute formatted percentage (one decimal place)
    answer = compute_percentage(shares_after_cutoff, total_2007_shares, decimals=1)

    # Persist answer for the evaluation harness
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
