import argparse

# Import augmented toolset that wraps the richer synthetic DB
from tools_augmented import (
    search_company_names,
    get_company_income_statement,
    get_numeric_value,
    calculate_percentage_ratio,
    format_ratio_as_percentage,
)


TARGET_KEYWORD = "duke"  # minimal keyword to discover the target company
BASIC_LINE_ITEM = "basic net income (loss) attributable to common shareholders"
DILUTED_LINE_ITEM = "diluted net income (loss) attributable to common shareholders"
TARGET_YEAR = 2008


def main():
    parser = argparse.ArgumentParser(
        description="Compute Duke Realty Corporation's 2008 basic net income as a percentage of diluted net income using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the exact company name via fuzzy search (1st hop)
    # ------------------------------------------------------------------
    matching_companies = search_company_names(TARGET_KEYWORD)
    if not matching_companies:
        raise RuntimeError("Target company not found in DB via search_company_names()")
    # We expect exactly one result – "duke realty corporation"
    company_name = matching_companies[0]

    # ------------------------------------------------------------------
    # 2. Retrieve its income-statement identifier (2nd hop)
    # ------------------------------------------------------------------
    stmt_id = get_company_income_statement(company_name)

    # ------------------------------------------------------------------
    # 3. Fetch the two required line-item values (3rd & 4th hops)
    # ------------------------------------------------------------------
    basic_val = get_numeric_value(stmt_id, BASIC_LINE_ITEM, TARGET_YEAR)
    diluted_val = get_numeric_value(stmt_id, DILUTED_LINE_ITEM, TARGET_YEAR)

    # ------------------------------------------------------------------
    # 4. Compute percentage and format (5th & 6th hops)
    # ------------------------------------------------------------------
    ratio = calculate_percentage_ratio(basic_val, diluted_val)
    answer = format_ratio_as_percentage(ratio, decimals=1)

    # ------------------------------------------------------------------
    # 5. Persist the outcome
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()