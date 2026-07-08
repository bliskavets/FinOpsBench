import argparse
from tools_augmented import (
    list_event_types,
    list_years_for_event_type,
    calculate_annual_loss_for_type,
    accumulate_losses_for_year_range,
)

"""correct_plan_augmented.py
================================
This script implements the reference solution for the *augmented* synthetic
catastrophe-loss environment.  The target question is:

    "What was the accumulated pre-tax catastrophe losses from 2010 to 2013 in
    millions?"

The agent now has a richer toolset.  To demonstrate a **multi-hop** reasoning
path (and to act as ground-truth for evaluation) we consciously *avoid* the
shortcut helper `accumulate_losses_for_year_range(..., use_pre_tax_table=True)`
that pulls data straight from the `annual_losses` table.  Instead, we:

1. Discover that the relevant event type is *Natural Catastrophe* by calling
   `list_event_types`.
2. Confirm that every year from 2010 through 2013 contains at least one such
   event via `list_years_for_event_type`.
3. For each year, sum the gross losses of natural-catastrophe events through
   `calculate_annual_loss_for_type` (those figures are equal to the pre-tax
   numbers that appear in the `annual_losses` table thanks to the DB
   generator, but the agent does not need to rely on that knowledge).
4. Aggregate the yearly totals and output the answer formatted to two decimal
   places.
"""

TARGET_EVENT_TYPE = "Natural Catastrophe"
START_YEAR = 2010
END_YEAR = 2013


def derive_total_via_multi_hop() -> float:
    """Follow the multi-step plan described in the module docstring."""
    # 1) Ensure the desired event type exists
    available_types = set(list_event_types())
    if TARGET_EVENT_TYPE not in available_types:
        raise RuntimeError(f"Expected event type '{TARGET_EVENT_TYPE}' not found in DB.")

    # 2) Verify coverage for each required year to guard against missing data
    nat_cat_years = set(list_years_for_event_type(TARGET_EVENT_TYPE))
    required_years = set(range(START_YEAR, END_YEAR + 1))
    missing_years = required_years - nat_cat_years
    if missing_years:
        raise RuntimeError(f"Database lacks natural-catastrophe events for years: {sorted(missing_years)}")

    # 3) Sum losses year by year using calculate_annual_loss_for_type
    running_total = 0.0
    for yr in range(START_YEAR, END_YEAR + 1):
        running_total += calculate_annual_loss_for_type(yr, TARGET_EVENT_TYPE)
    return running_total


def sanity_check_against_direct_tool(multi_hop_total: float) -> None:
    """Optional – compare with the dedicated accumulate helper for robustness."""
    direct_total = accumulate_losses_for_year_range(START_YEAR, END_YEAR, use_pre_tax_table=True)
    # Allow a tiny numerical tolerance due to floating-point rounding.
    if abs(multi_hop_total - direct_total) > 1e-6:
        raise AssertionError(
            f"Multi-hop total {multi_hop_total} disagrees with direct total {direct_total}"
        )


def main():
    parser = argparse.ArgumentParser(description="Reference solution – augmented environment")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    total_loss = derive_total_via_multi_hop()

    # Perform an internal consistency check (does not influence the answer)
    sanity_check_against_direct_tool(total_loss)

    answer_str = f"{total_loss:.2f}"
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()