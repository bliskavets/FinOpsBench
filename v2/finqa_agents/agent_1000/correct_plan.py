import argparse
from pathlib import Path
import statistics
from tools import (
    get_available_years_of_deductions,
    get_deduction_amount_absolute,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average of deductions during the period 2003–2006 using the high-level tools."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the final answer string will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover which fiscal years have deduction information.
    # ------------------------------------------------------------------
    years = get_available_years_of_deductions()

    # The question specifies the period 2003–2006 (inclusive).  Filter the
    # returned years so we only work with that range – this makes the logic
    # robust even if the database later contains additional, unrelated years.
    period_years = [y for y in years if 2003 <= y <= 2006]
    if not period_years:
        raise ValueError("No deduction data found for the 2003–2006 period.")

    # ------------------------------------------------------------------
    # 2. Retrieve the absolute deduction amounts for each relevant year.
    # ------------------------------------------------------------------
    deduction_amounts = [get_deduction_amount_absolute(y) for y in period_years]

    # ------------------------------------------------------------------
    # 3. Compute the average and format it to two decimal places as required.
    # ------------------------------------------------------------------
    average_value = statistics.mean(deduction_amounts)
    answer = f"{average_value:.2f}"

    # ------------------------------------------------------------------
    # 4. Persist the answer so that the evaluation harness can read it.
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(answer)


if __name__ == "__main__":
    main()
