import argparse
from typing import List

from tools_augmented import (
    fetch_plan_id,
    list_regions_by_us_flag,
    get_expense_local,
    get_fx_rate,
    convert_to_usd,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# CONSTANTS THAT ENCODE THE QUESTION WE WANT TO ANSWER
# ---------------------------------------------------------------------------
PLAN_NAME = "defined benefit"  # the retirement‐plan category mentioned
TARGET_YEAR = 2010             # fiscal 2010  → “new” value
REFERENCE_YEAR = 2009          # fiscal 2009  → “old” value


# ---------------------------------------------------------------------------
# HELPER LOGIC
# ---------------------------------------------------------------------------

def aggregate_non_us_expense_usd(plan_id: int, fiscal_year: int) -> float:
    """Return *total* expense (in USD millions) for a given plan & year,
    aggregated across *all* non-US regions.
    """
    total_usd: float = 0.0

    non_us_regions: List[int] = list_regions_by_us_flag(False)
    for region_id in non_us_regions:
        # Some non-US regions in the DB may not have an entry for the
        # specified plan/year. We ignore those silently.
        try:
            amount_local, currency = get_expense_local(plan_id, region_id, fiscal_year)
        except ValueError:
            # No row –> continue with next region
            continue

        fx_rate = get_fx_rate(fiscal_year, currency)
        amount_usd = convert_to_usd(amount_local, fx_rate)
        total_usd += amount_usd

    return round(total_usd, 4)  # keep precision for later %-change calc


# ---------------------------------------------------------------------------
# MAIN ENTRY-POINT
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute % change in total expense for non-US defined-benefit plan (2009→2010)"
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer.")
    args = parser.parse_args()

    # 1) Resolve the plan_id from the human-readable plan name.
    plan_id = fetch_plan_id(PLAN_NAME)

    # 2) Aggregate expense across *all* non-US regions for the two years.
    expense_2010_usd = aggregate_non_us_expense_usd(plan_id, TARGET_YEAR)
    expense_2009_usd = aggregate_non_us_expense_usd(plan_id, REFERENCE_YEAR)

    # 3) Convert to percentage change, rounded to 1-dp.
    pct_change = calculate_percentage_change(expense_2010_usd, expense_2009_usd)

    answer = f"{pct_change}%"
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
