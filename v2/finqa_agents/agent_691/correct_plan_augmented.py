import argparse
from tools_augmented import (
    search_factors_by_keywords,
    get_fiscal_years_with_factors,
    get_previous_fiscal_year,
    get_after_tax_earnings,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage reduction in after-tax JV earnings (augmented env)"
    )
    parser.add_argument("--output", required=True, help="Path to save the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Locate the *factor_id*s that correspond to the two narrative cues.
    # ------------------------------------------------------------------
    consumer_spending_factor_ids = search_factors_by_keywords(
        ["consumer", "spending", "cpw"]
    )
    fx_factor_ids = search_factors_by_keywords(
        ["foreign", "currency", "exchange", "hdj"]
    )
    if not consumer_spending_factor_ids or not fx_factor_ids:
        raise RuntimeError("Failed to locate one or both narrative factors in the catalogue.")

    # The data generator guarantees uniqueness; take the first element.
    consumer_spending_factor_id = consumer_spending_factor_ids[0]
    fx_factor_id = fx_factor_ids[0]

    # ------------------------------------------------------------------
    # 2. Find fiscal years that are tagged with *both* factors.
    # ------------------------------------------------------------------
    candidate_years = get_fiscal_years_with_factors(
        [consumer_spending_factor_id, fx_factor_id], match_all=True
    )
    if not candidate_years:
        raise RuntimeError("No fiscal year contains both key factors.")

    # If multiple years (unlikely) pick the earliest one.
    fiscal_year = min(candidate_years)

    # ------------------------------------------------------------------
    # 3. Determine the immediately preceding fiscal year.
    # ------------------------------------------------------------------
    prev_year = get_previous_fiscal_year(fiscal_year)
    if prev_year is None:
        raise RuntimeError("Previous fiscal year not found in database.")

    # ------------------------------------------------------------------
    # 4. Retrieve the after-tax earnings for the two years.
    # ------------------------------------------------------------------
    current_earnings = get_after_tax_earnings(fiscal_year)
    previous_earnings = get_after_tax_earnings(prev_year)
    if current_earnings is None or previous_earnings is None:
        raise RuntimeError("Missing earnings data for required fiscal years.")

    # ------------------------------------------------------------------
    # 5. Calculate the percentage change (negative => reduction).
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(current_earnings, previous_earnings)

    # ------------------------------------------------------------------
    # 6. Format and persist the answer.
    # ------------------------------------------------------------------
    answer = f"{pct_change:.1f}%"
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()