import argparse
from tools_augmented import (
    list_companies,
    get_company_id,
    list_financial_categories,
    get_category_id,
    get_quarterly_amounts,
    aggregate_annual_total,
    calculate_percentage_growth,
)

def main():
    parser = argparse.ArgumentParser(
        description="Derive Schlumberger interest-expense growth 2010→2011 using augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ----- Hop 1: Discover the company ID we care about -------------------
    companies = list_companies()  # ["Baker Hughes", "Halliburton", ...]
    target_company_name = "Schlumberger"
    if target_company_name not in companies:
        raise RuntimeError("Target company not present in DB – data generation error.")
    schlumb_id = get_company_id(target_company_name)

    # ----- Hop 2: Discover the financial category ID ----------------------
    categories = list_financial_categories()
    target_category_name = "Interest Expense"
    if target_category_name not in categories:
        raise RuntimeError("Target category not present in DB – data generation error.")
    interest_cat_id = get_category_id(target_category_name)

    # ----- Hop 3: Fetch quarterly data for each relevant year -------------
    qtrs_2010 = get_quarterly_amounts(schlumb_id, interest_cat_id, 2010)
    qtrs_2011 = get_quarterly_amounts(schlumb_id, interest_cat_id, 2011)

    # ----- Hop 4: Aggregate to annual totals ------------------------------
    total_2010 = aggregate_annual_total(qtrs_2010)  # 207.0
    total_2011 = aggregate_annual_total(qtrs_2011)  # 298.0

    # ----- Hop 5: Calculate percentage growth -----------------------------
    growth_pct = calculate_percentage_growth(total_2010, total_2011)  # "44%"

    # ----- Output ----------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(growth_pct)


if __name__ == "__main__":
    main()