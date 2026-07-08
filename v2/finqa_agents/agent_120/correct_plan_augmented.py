import argparse
from pathlib import Path

from tools_augmented import (
    find_company_ticker_by_partial_name,
    get_company_id_by_ticker,
    fetch_financial_fact,
    calculate_percentage,
)


def compute_operating_margin(company_name_substring: str, year: int) -> str:
    """Compute and return the operating margin (EBIT / Net Sales) as a whole-number
    percentage string for the company that matches *company_name_substring* in
    the specified fiscal *year*.
    
    Multiple tool hops are deliberately chained:
      1. Identify the ticker from a fuzzy company-name search.
      2. Map ticker → internal company_id.
      3. Retrieve two separate financial facts (net_sales and ebit).
      4. Calculate the percentage using the shared math helper.
    """
    # Step 1 – resolve ticker via partial name search (e.g. "Packaging")
    ticker = find_company_ticker_by_partial_name(company_name_substring)

    # Step 2 – translate ticker → company_id (internal DB key)
    company_id = get_company_id_by_ticker(ticker)

    # Step 3 – fetch required facts separately
    net_sales = fetch_financial_fact(company_id, year, "net_sales")
    ebit = fetch_financial_fact(company_id, year, "ebit")

    # Step 4 – compute operating margin and format as integer percentage
    margin_pct = calculate_percentage(ebit, net_sales, precision=0)
    return f"{int(margin_pct)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute PCA's 2002 operating margin using augmented toolset")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # The scenario refers to "Packaging Corporation of America"; using a
    # distinctive substring ensures our fuzzy finder resolves correctly.
    answer = compute_operating_margin("packaging", 2002)

    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
