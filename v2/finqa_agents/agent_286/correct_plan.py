import argparse
from pathlib import Path

# Import the public tools that were defined in tools.py
from tools import (
    get_fuel_expense_musd,
    one_cent_price_increase_cost_musd,
    calculate_percentage,
)


def main():
    """Derive the anticipated % increase in 2016 aircraft-fuel expense."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – retrieve the baseline (2015) aircraft-fuel expense.
    # ------------------------------------------------------------------
    fuel_expense_2015_musd = get_fuel_expense_musd(2015)

    # ------------------------------------------------------------------
    # Step 2 – obtain the forecasted incremental cost for a 1-cent-per-gallon
    #          fuel-price increase for calendar year 2016.
    # ------------------------------------------------------------------
    incremental_cost_2016_musd = one_cent_price_increase_cost_musd(2016)

    # ------------------------------------------------------------------
    # Step 3 – convert the incremental cost into a percentage of the 2015
    #          baseline using the dedicated arithmetic helper.
    # ------------------------------------------------------------------
    pct_increase = calculate_percentage(
        numerator=incremental_cost_2016_musd,
        denominator=fuel_expense_2015_musd,
    )

    # The expected formatting keeps two decimals followed by the percent sign.
    answer = f"{pct_increase:.2f}%"

    # Persist the answer so the evaluation harness can pick it up.
    output_path = Path(args.output)
    output_path.write_text(answer)


if __name__ == "__main__":
    main()
