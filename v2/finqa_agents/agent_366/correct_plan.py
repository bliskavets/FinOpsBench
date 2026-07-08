import argparse
from pathlib import Path

# Import the public tools that an agent would also have access to
from tools import (
    list_years_with_payments,
    get_benefit_payment,
    calculate_percent_growth,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file that will hold the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Discover what years are available in the synthetic DB.
    # ------------------------------------------------------------------
    years_available = list_years_with_payments()

    # The question asks specifically for growth between 2011 and 2012.
    required_years = {2011, 2012}
    if not required_years.issubset(years_available):
        missing = required_years.difference(years_available)
        raise RuntimeError(f"Required year(s) missing from database: {missing}")

    # ------------------------------------------------------------------
    # Step-2: Retrieve the raw benefit payment amounts for the two years.
    # ------------------------------------------------------------------
    payment_2011 = get_benefit_payment(2011)
    payment_2012 = get_benefit_payment(2012)

    # ------------------------------------------------------------------
    # Step-3: Calculate percentage growth using helper tool.
    # ------------------------------------------------------------------
    growth_pct = calculate_percent_growth(payment_2011, payment_2012)

    # ------------------------------------------------------------------
    # Step-4: Format and persist the answer.
    # ------------------------------------------------------------------
    answer_str = f"{growth_pct}%"  # format per disclosure (two decimals already rounded by tool)

    output_path = Path(args.output)
    output_path.write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()