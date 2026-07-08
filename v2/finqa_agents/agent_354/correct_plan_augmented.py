import argparse
from typing import List

# Bring in the augmented toolset abstractions
from tools_augmented import (
    find_plan_id_by_name,
    list_contribution_years_for_plan,
    get_contribution_amount_cents,
    convert_cents_to_dollars,
    calculate_average,
)


def _select_target_years(years: List[int]) -> List[int]:
    """Return exactly [2000, 2001, 2002] if all are present in the supplied list."""
    target = [y for y in years if 2000 <= y <= 2002]
    # Ensure deterministic order (ascending)
    target.sort()
    # Validate presence of all three years
    if target != [2000, 2001, 2002]:
        raise ValueError("Database missing one or more required contribution years (2000–2002)")
    return target


def main():
    parser = argparse.ArgumentParser(
        description="Compute average 401(k) company-match contribution for 2000-2002 using augmented toolset"
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ----- Step 1: identify the retirement plan ID we care about -----
    plan_id = find_plan_id_by_name("401(k) Savings Plan")

    # ----- Step 2: discover which years have recorded company-match entries -----
    recorded_years = list_contribution_years_for_plan(plan_id, contribution_type="company_match")

    # ----- Step 3: isolate the specific years referenced in the question -----
    target_years = _select_target_years(recorded_years)

    # ----- Step 4: fetch the contribution amounts (stored in cents) for each year -----
    contributions_dollars: List[float] = []
    for yr in target_years:
        cents = get_contribution_amount_cents(plan_id, yr, contribution_type="company_match")
        dollars = convert_cents_to_dollars(cents)
        contributions_dollars.append(dollars)

    # ----- Step 5: compute the arithmetic mean of the three yearly figures -----
    avg_contribution = calculate_average(contributions_dollars)

    # ----- Step 6: write the answer with 5 decimal places -----
    with open(args.output, "w") as f:
        f.write(f"{avg_contribution:.5f}")


if __name__ == "__main__":
    main()
