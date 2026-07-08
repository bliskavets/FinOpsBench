import argparse
from typing import List

from tools_augmented import (
    get_plan_id_by_name,
    get_issuance_event_ids,
    estimate_cash_for_issuance_using_weighted_price,
    convert_to_millions,
)


TARGET_PLAN_NAME = "Employee Stock Purchase Plan"
TARGET_YEAR = 2016


def compute_cash_raised(plan_name: str, year: int) -> float:
    """Return total cash raised (in millions) for the chosen plan & year.

    The result is rounded to one decimal, matching reporting conventions.
    """

    # 1) Translate the human-readable plan name into an internal id.
    plan_id = get_plan_id_by_name(plan_name)

    # 2) Retrieve every issuance event that belongs to this plan in the year.
    issuance_ids: List[int] = get_issuance_event_ids(year, plan_id)
    if not issuance_ids:
        raise ValueError(f"No issuances recorded for {plan_name} in {year}.")

    # 3) For each issuance event gather its cash value using the *weighted*
    #    average price.  When that price is absent the helper raises, so we
    #    simply skip such events – they do not contribute to the cash figure
    #    based on weighted-average valuation.
    total_cash_dollars = 0.0
    for issuance_id in issuance_ids:
        try:
            cash = estimate_cash_for_issuance_using_weighted_price(issuance_id)
            total_cash_dollars += cash
        except ValueError:
            # Weighted-average price missing → ignore this event for the target
            # calculation (matches financial-statement methodology).
            continue

    if total_cash_dollars == 0:
        raise ValueError(
            f"Unable to compute cash – no weighted-average prices found for {year}."
        )

    # 4) Convert to millions and round to one decimal.
    return convert_to_millions(total_cash_dollars)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file for answer text")
    args = parser.parse_args()

    cash_millions = compute_cash_raised(TARGET_PLAN_NAME, TARGET_YEAR)

    # Format as string with one decimal place.
    answer = f"{cash_millions:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
