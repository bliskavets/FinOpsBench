import argparse
from typing import List

from tools_augmented import (
    search_companies,
    list_dividend_years,
    get_dividend_amount,
)

# ---------------------------------------------------------------------------
# Helper logic that deliberately performs several hops through the tool layer
# rather than relying on a single aggregated helper.  This mirrors the kind
# of reasoning an autonomous agent is expected to carry out.
# ---------------------------------------------------------------------------

def locate_republic_ticker() -> str:
    """Use the *search_companies* abstraction to find the ticker symbol for
    "Republic Services, Inc.".  The function is tolerant to case variations
    and returns the first matching ticker (there should be exactly one)."""
    matches = search_companies("Republic Services")
    if not matches:
        raise RuntimeError("Could not find Republic Services in DB via search_companies().")
    return matches[0]["ticker"]


def collect_cash_dividends(ticker: str, years: List[int]) -> List[float]:
    """Retrieve the *cash* dividend (in millions USD) for each of the specified
    *years* using *get_dividend_amount*.  The returned list preserves the input
    year order.
    """
    amounts = []
    for yr in years:
        amt = get_dividend_amount(ticker=ticker, year=yr, dividend_type="cash")
        if amt is None:
            raise ValueError(f"Missing cash dividend for {ticker} in {yr}.")
        amounts.append(amt)
    return amounts


def compute_total_dividend() -> float:
    """End-to-end orchestration: locate the company, ensure dividend years are
    available, fetch individual amounts and return the total (in millions)."""
    ticker = locate_republic_ticker()

    # We are interested in the closed interval 2016-2018
    target_years = [2016, 2017, 2018]

    # Sanity-check availability via *list_dividend_years*
    available_years = list_dividend_years(ticker=ticker, dividend_type="cash")
    for yr in target_years:
        if yr not in available_years:
            raise RuntimeError(f"Required year {yr} not found for ticker {ticker}.")

    # Fetch and sum
    amounts = collect_cash_dividends(ticker, target_years)
    return sum(amounts)


def main():
    parser = argparse.ArgumentParser(
        description="Compute total cash dividend declared from 2016 to 2018 for Republic Services using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    total_millions = compute_total_dividend()

    # Format: one decimal if needed, otherwise integer-like string
    answer_str = ("{:.1f}" if total_millions % 1 else "{:.0f}").format(total_millions)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
