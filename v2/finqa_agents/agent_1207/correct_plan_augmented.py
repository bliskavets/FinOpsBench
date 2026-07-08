import argparse
from tools_augmented import (
    find_company_id_by_name,
    list_available_years_for_company,
    get_reporting_period_id,
    get_translation_adjustment_balance,
    divide_and_round,
)


def compute_ratio_for_devon_2005_to_2004() -> str:
    """Compute the ratio of Devon 2019’s cumulative translation adjustments
    (2005 ÷ 2004) rounded to one decimal place.

    Logical steps (each maps to at least one tool call):
    1. Resolve the internal *company_id* for "Devon 2019" using a fuzzy name search.
    2. Discover which calendar years are present for that company just to confirm
       2004 and 2005 data exists (defensive programming / extra hop).
    3. Obtain the *period_id* for December-31-2004 and December-31-2005.
    4. Fetch the two balances via the (company_id, period_id) composite key.
    5. Divide and round the result to one decimal place.
    6. Convert to string so the caller receives a JSON-serialisable scalar.
    """

    # 1. Company resolution --------------------------------------------------
    company_id = find_company_id_by_name("Devon 2019")

    # 2. Verify years are available -----------------------------------------
    years_available = list_available_years_for_company(company_id)
    if 2004 not in years_available or 2005 not in years_available:
        raise ValueError("Required years (2004 & 2005) are missing in DB for Devon 2019.")

    # 3. Resolve reporting-period IDs ---------------------------------------
    period_2004_id = get_reporting_period_id(2004, "December 31")
    period_2005_id = get_reporting_period_id(2005, "December 31")

    # 4. Grab balances -------------------------------------------------------
    balance_2004 = get_translation_adjustment_balance(company_id, period_2004_id)
    balance_2005 = get_translation_adjustment_balance(company_id, period_2005_id)

    # 5. Compute ratio -------------------------------------------------------
    ratio = divide_and_round(balance_2005, balance_2004, decimals=1)

    # 6. Return as string ----------------------------------------------------
    return str(ratio)


def main():
    parser = argparse.ArgumentParser(description="Compute ratio of Devon 2019 translation adjustments (2005/2004).")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_ratio_for_devon_2005_to_2004()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
