import argparse
import re
from tools_augmented import (
    search_companies,
    list_fiscal_years,
    list_cash_flow_categories_for_company,
    get_cash_flow_amount,
    compute_absolute_percentage_change,
)


def _discover_skyworks_ticker() -> str:
    """Return the ticker symbol for the company whose name contains the word
    'skyworks'.  Uses the generic company-search tool so we do not rely on any
    hard-coded ticker value.
    """
    matches = search_companies("skyworks")
    if not matches:
        raise RuntimeError("No company matching keyword 'skyworks' found in DB.")
    # In the augmented DB there is only one such company; pick the first.
    ticker, _ = matches[0]
    return ticker


def _locate_investing_outflow_category(ticker: str) -> str:
    """From the full set of cash-flow line items for *ticker* identify the one
    that corresponds to *net cash used in investing activities*.  We detect it
    via case-insensitive pattern matching so that the exact spacing / casing in
    the DB does not need to be known in advance.
    """
    categories = list_cash_flow_categories_for_company(ticker)
    pattern = re.compile(r"net\s+cash\s+used\s+in\s+investing\s+activities", re.I)
    for cat in categories:
        if pattern.fullmatch(cat.strip()):
            return cat
    raise RuntimeError("Investing-activities outflow category not found for company " + ticker)


def _select_years(ticker: str):
    """Return the pair (new_year, old_year) = (2010, 2009) if they exist, else
    raise an error.  We discover available years dynamically to avoid hard
    coding them in the main logic path.
    """
    years = list_fiscal_years(ticker)
    if 2010 not in years or 2009 not in years:
        raise RuntimeError("Required fiscal years 2010 & 2009 missing for company " + ticker)
    return 2010, 2009


def main():
    # 1. Figure out the correct company ticker via fuzzy search.
    ticker = _discover_skyworks_ticker()

    # 2. Identify the cash-flow category we need.
    category = _locate_investing_outflow_category(ticker)

    # 3. Determine which fiscal years are relevant (should yield 2010 vs 2009).
    year_new, year_old = _select_years(ticker)

    # 4. Fetch the signed cash-flow figures.
    amount_new = get_cash_flow_amount(ticker, year_new, category)
    amount_old = get_cash_flow_amount(ticker, year_old, category)

    # 5. Compute the percentage change on absolute magnitudes.
    pct_change = compute_absolute_percentage_change(amount_new, amount_old)

    # 6. Round to one decimal place and format with a percent sign.
    answer = f"{round(pct_change, 1)}%"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer should be written.")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
