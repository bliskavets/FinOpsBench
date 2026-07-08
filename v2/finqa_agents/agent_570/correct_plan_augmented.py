import argparse

from tools_augmented import (
    list_all_companies,
    get_company_id_by_name,
    list_income_statement_years,
    get_statement_id,
    get_line_item_amount,
    calculate_difference,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the net change in net revenue from 2009 to 2010 using the augmented toolset."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the final answer should be written."
    )
    args = parser.parse_args()

    # --------------------------------------------------------------
    # Step 1: Identify the target company among all companies stored
    # --------------------------------------------------------------
    target_name = "Entergy Corporation"
    all_companies = list_all_companies()
    if target_name not in all_companies:
        raise ValueError(f"{target_name} not found in the company list. Available companies: {all_companies}")

    company_id = get_company_id_by_name(target_name)
    if company_id is None:
        raise ValueError("Failed to resolve company ID for Entergy Corporation.")

    # --------------------------------------------------------------
    # Step 2: Discover which years have Income Statements for Entergy
    # --------------------------------------------------------------
    years_available = list_income_statement_years(company_id)
    if 2009 not in years_available or 2010 not in years_available:
        raise ValueError("Required fiscal years 2009 & 2010 are missing for the company.")

    # --------------------------------------------------------------
    # Step 3: Retrieve the statement IDs for 2009 and 2010
    # --------------------------------------------------------------
    stmt_id_2009 = get_statement_id(company_id, 2009, "Income Statement")
    stmt_id_2010 = get_statement_id(company_id, 2010, "Income Statement")
    if stmt_id_2009 is None or stmt_id_2010 is None:
        raise ValueError("Could not locate income statements for both years.")

    # --------------------------------------------------------------
    # Step 4: Extract the Net revenue line item for each statement
    # --------------------------------------------------------------
    revenue_2009 = get_line_item_amount(stmt_id_2009, "Net revenue")
    revenue_2010 = get_line_item_amount(stmt_id_2010, "Net revenue")
    if revenue_2009 is None or revenue_2010 is None:
        raise ValueError("Net revenue line item missing for one of the years.")

    # --------------------------------------------------------------
    # Step 5: Compute the net change
    # --------------------------------------------------------------
    net_change = calculate_difference(revenue_2010, revenue_2009)

    # --------------------------------------------------------------
    # Step 6: Persist the answer
    # --------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()