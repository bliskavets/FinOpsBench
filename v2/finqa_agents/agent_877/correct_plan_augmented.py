import argparse
from typing import List, Dict, Optional

# Import the tools that an agent will also have access to
from tools_augmented import (
    list_years_for_category,
    list_quarters_for_year,
    get_debt_sec_loans_amount_for_quarter,
    sum_values,
    get_max_value,
)


def compute_max_debt_sec_loans() -> Optional[int]:
    """Follow a multi-hop chain to recover the *largest* yearly amount (in
    millions) for the line-item «debt securities and loans» for the fiscal
    years 2013-2015.

    Hop sequence:
        1. Discover all fiscal years that contain data for the target
           category (tool: list_years_for_category).
        2. Restrict the set to the three years mentioned in the question.
        3. For each of those years, enumerate the four quarters
           (tool: list_quarters_for_year).
        4. Fetch the per-quarter figures (tool: get_debt_sec_loans_amount_for_quarter).
        5. Aggregate the four quarters to a yearly total (tool: sum_values).
        6. Compute the maximum across the yearly totals (tool: get_max_value).
    """

    # Step 1 – discover available years in the DB
    available_years: List[int] = list_years_for_category("debt securities and loans")

    # Step 2 – we only care about 2013, 2014 and 2015 as per task wording
    target_years = [yr for yr in available_years if yr in (2013, 2014, 2015)]

    yearly_totals: Dict[int, int] = {}

    for year in target_years:
        # Step 3 – get list of quarters for this year
        quarters: List[int] = list_quarters_for_year(year)

        # Step 4 – retrieve amounts for each quarter
        per_quarter_amounts: List[int] = []
        for q in quarters:
            amt = get_debt_sec_loans_amount_for_quarter(year, q)
            if amt is not None:
                per_quarter_amounts.append(amt)

        # Defensive: ensure we indeed collected four quarters
        if len(per_quarter_amounts) != 4:
            raise ValueError(f"Expected 4 quarters for year {year}, got {len(per_quarter_amounts)}")

        # Step 5 – yearly aggregation
        yearly_total = sum_values(per_quarter_amounts)
        yearly_totals[year] = yearly_total

    # Step 6 – determine the maximum value among the three yearly totals
    max_value: Optional[int] = get_max_value(list(yearly_totals.values()))
    return max_value


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute the largest yearly amount for debt securities & loans")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_max_debt_sec_loans()

    # Persist the answer as a plain string so the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(answer))


if __name__ == "__main__":
    main()
