import argparse
from tools import (
    find_fiscal_years_with_description_substrings,
    get_previous_fiscal_year,
    get_after_tax_earnings,
    calculate_percentage_change,
)

def main():
    parser = argparse.ArgumentParser(description="Compute the required percentage reduction")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # 1. Identify the fiscal year whose drivers mention the specific factors.
    substrings = [
        "consumer spending",  # increased consumer spending
        "cpw",                # Cereal Partners Worldwide
        "foreign currency exchange",  # unfavorable FX
        "hdj",               # Häagen-Dazs Japan, Inc.
    ]
    matching_years = find_fiscal_years_with_description_substrings(substrings)
    if not matching_years:
        raise RuntimeError("No fiscal year found containing all required factors in the description.")

    # If multiple years match (unlikely but safe-guard), pick the earliest –
    # the wording in the scenario implies only one such year exists.
    fiscal_year = min(matching_years)

    # 2. Retrieve the previous fiscal year.
    prev_year = get_previous_fiscal_year(fiscal_year)
    if prev_year is None:
        raise RuntimeError(f"Previous fiscal year for {fiscal_year} not present in database.")

    # 3. Fetch after-tax earnings for both years.
    current_earnings = get_after_tax_earnings(fiscal_year)
    previous_earnings = get_after_tax_earnings(prev_year)
    if current_earnings is None or previous_earnings is None:
        raise RuntimeError("Missing earnings data for one of the required fiscal years.")

    # 4. Calculate the percentage change.
    pct_change = calculate_percentage_change(current_earnings, previous_earnings)

    # 5. Format to one decimal place with the percent sign.
    answer = f"{pct_change:.1f}%"

    # 6. Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
