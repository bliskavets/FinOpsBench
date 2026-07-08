import argparse
from typing import Dict

from tools_augmented import (
    get_category_id_by_name,
    get_liability_amount,
    get_precalculated_total_liabilities,
    get_all_liability_amounts_for_year,
)


def compute_percentage(year: int = 2017) -> str:
    """Compute the percentage share of *income-tax related liabilities* within
    *total regulatory liabilities* for *year* using the **augmented** tool-set.

    The calculation is purposely performed in multiple hops to mimic how an
    agent would have to chain tools together:

    1. Convert the human-readable category name to its internal *category_id*
       using *get_category_id_by_name*.
    2. Fetch the liability *amount* for that *(year, category_id)* pair via
       *get_liability_amount*.
    3. Retrieve the overall *total regulatory liabilities* for the same year.
       We try the convenience function *get_precalculated_total_liabilities*;
       if, for some reason, the total is not stored there we fall back to
       re-computing it by summing **all** granular liability amounts that we
       can obtain through *get_all_liability_amounts_for_year*.
    4. Calculate (category / total) ⋅ 100 and round to the nearest whole
       percent, matching the presentation style used in the original filing.
    """

    # Step 1 – obtain surrogate key for the category name
    cat_id = get_category_id_by_name("income taxes recovered through rates")
    if cat_id is None:
        raise ValueError("Could not resolve category ID for income-tax liabilities.")

    # Step 2 – fetch the specific amount for the requested year
    income_tax_amount = get_liability_amount(year, cat_id)
    if income_tax_amount is None:
        raise ValueError(f"Income-tax liability amount missing for year {year}.")

    # Step 3 – get total regulatory liabilities (prefer pre-calculated number)
    total_liab = get_precalculated_total_liabilities(year)
    if total_liab is None:
        # Fall back to summing granular rows (this keeps the answer reachable
        # even if the convenience total is absent or if an agent chooses a
        # different path).
        all_amts: Dict[str, float] = get_all_liability_amounts_for_year(year)
        if not all_amts:
            raise ValueError(f"No liability entries found for year {year} to compute total.")
        total_liab = sum(all_amts.values())

    # Step 4 – percentage calculation and rounding
    percentage = round((income_tax_amount / total_liab) * 100)
    return f"{percentage}%"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the percentage share of income-tax liabilities within total regulatory liabilities (augmented env)."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
