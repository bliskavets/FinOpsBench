import argparse
from typing import List

from tools_augmented import (
    list_all_company_symbols,
    get_company_name,
    get_available_years_for_company,
    get_average_repurchase_price,
    compute_percentage_change,
)


TARGET_COMPANY_KEYWORD = "Schlumberger"  # keyword to identify the target firm
TARGET_START_YEAR = 2007
TARGET_END_YEAR = 2009


def identify_schlumberger_symbol() -> str:
    """Return the ticker symbol that corresponds to Schlumberger Limited.

    We search through all symbols exposed by the database and pick the one
    whose company name includes the keyword "Schlumberger" (case-insensitive).
    """
    for symbol in list_all_company_symbols():
        name = get_company_name(symbol)
        if TARGET_COMPANY_KEYWORD.lower() in name.lower():
            return symbol
    raise RuntimeError("Could not locate Schlumberger in the companies table.")


def ensure_required_years_available(years: List[int]):
    """Guard clause to assert that both 2007 and 2009 exist in *years*."""
    missing = [y for y in (TARGET_START_YEAR, TARGET_END_YEAR) if y not in years]
    if missing:
        raise ValueError(f"Missing share-repurchase data for year(s): {missing}")


def main():
    parser = argparse.ArgumentParser(description="Compute % change in Schlumberger share-repurchase price from 2007 to 2009.")
    parser.add_argument("--output", required=True, help="File path to write the final answer string.")
    args = parser.parse_args()

    # Step 1: discover Schlumberger's ticker symbol within the database
    slb_symbol = identify_schlumberger_symbol()

    # Step 2: determine which years have data for Schlumberger
    available_years = get_available_years_for_company(slb_symbol)
    ensure_required_years_available(available_years)

    # Step 3: fetch the average repurchase prices for 2007 and 2009
    price_2007 = get_average_repurchase_price(slb_symbol, TARGET_START_YEAR)
    price_2009 = get_average_repurchase_price(slb_symbol, TARGET_END_YEAR)

    # Step 4: compute the percentage change (expected to be negative)
    pct_change_int = compute_percentage_change(price_2007, price_2009)

    answer = f"{pct_change_int}%"  # e.g., "-23%"

    # Persist answer for the evaluation harness
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()