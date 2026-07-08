import argparse
from tools_augmented import (
    list_dividend_years_for_venture,
    get_cash_dividend_payments,
    sum_values,
    calculate_percentage_growth,
)


TARGET_VENTURE = "China Acetate Ventures"


def _format_percentage(value: float) -> str:
    """Format float to single-decimal percentage string (e.g., 26.79 → "26.8%")"""
    formatted = f"{value:.1f}%"
    if formatted.endswith(".0%"):
        # strip trailing .0 for nicer presentation
        formatted = formatted.replace(".0%", "%")
    return formatted


def main():
    parser = argparse.ArgumentParser(description="Compute dividend growth from 2009 to 2010.")
    parser.add_argument("--output", required=True, help="Destination file path for the answer text.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Verify that our venture actually has cash-dividend records
    #         for the two years of interest.
    # ------------------------------------------------------------------
    available_years = list_dividend_years_for_venture(TARGET_VENTURE, payment_type="cash")
    if 2009 not in available_years or 2010 not in available_years:
        raise RuntimeError("Required years (2009, 2010) missing for target venture.")

    # ------------------------------------------------------------------
    # Step-2: Retrieve *individual* cash-dividend payments for each year
    #         and aggregate them using `sum_values`.
    # ------------------------------------------------------------------
    payments_2009 = get_cash_dividend_payments(TARGET_VENTURE, 2009)
    payments_2010 = get_cash_dividend_payments(TARGET_VENTURE, 2010)

    total_2009 = sum_values(payments_2009)
    total_2010 = sum_values(payments_2010)

    # ------------------------------------------------------------------
    # Step-3: Compute the percentage growth from 2009 → 2010
    # ------------------------------------------------------------------
    growth_pct = calculate_percentage_growth(total_2009, total_2010)

    # ------------------------------------------------------------------
    # Step-4: Human-readable formatting and output persistence
    # ------------------------------------------------------------------
    answer = _format_percentage(growth_pct)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
