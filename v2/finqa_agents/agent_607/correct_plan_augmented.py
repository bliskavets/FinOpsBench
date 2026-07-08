import argparse

from tools_augmented import (
    convert_natural_date_to_iso,
    find_company_id,
    get_normalised_value,
    compute_total_profit,
)

# ---------------------------------------------------------------------------
# Constants that describe the question we need to solve
# ---------------------------------------------------------------------------
COMPANY_NAME = "Global Payments"
HUMAN_START_DATE = "may 31 2012"
HUMAN_END_DATE = "may 31 2015"
INITIAL_INVESTMENT_DOLLARS = 1_000_000  # $1,000,000


# ---------------------------------------------------------------------------
# Main step-by-step plan (pure Python, no LLM magic)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Convert human-readable dates to the ISO format (YYYY-MM-DD)
    start_iso = convert_natural_date_to_iso(HUMAN_START_DATE)
    end_iso = convert_natural_date_to_iso(HUMAN_END_DATE)

    # 2. Resolve the company name to its internal database identifier
    company_id = find_company_id(COMPANY_NAME)
    if company_id is None:
        raise RuntimeError(f"Company '{COMPANY_NAME}' not found in the database.")

    # 3. Fetch the $100-normalised cumulative values for both dates
    start_cum_val = get_normalised_value(company_id, start_iso)
    end_cum_val = get_normalised_value(company_id, end_iso)

    if start_cum_val is None or end_cum_val is None:
        raise RuntimeError("Necessary cumulative value(s) missing from the DB.")

    # 4. Compute the absolute dollar profit of the investment
    total_profit = compute_total_profit(
        INITIAL_INVESTMENT_DOLLARS, start_cum_val, end_cum_val
    )

    # 5. Persist the answer so that the evaluation script can read it
    with open(args.output, "w") as f:
        f.write(str(total_profit))


if __name__ == "__main__":
    main()
