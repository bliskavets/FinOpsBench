import argparse
from pathlib import Path

# Import only the public-facing tools from the *augmented* toolkit
from tools_augmented import (
    get_division_id_by_name,
    get_specific_expense,
    get_one_cent_price_increase_impact,
    calculate_percentage,
)

def main():
    """Compute the anticipated % increase in 2016 aircraft-fuel expense."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣   Identify the internal ID of the *mainline* business division
    # ------------------------------------------------------------------
    mainline_div_id = get_division_id_by_name("mainline")

    # ------------------------------------------------------------------
    # 2️⃣   Retrieve 2015 baseline fuel expense for that division (M USD)
    # ------------------------------------------------------------------
    fuel_expense_2015_musd = get_specific_expense(
        division_id=mainline_div_id,
        fiscal_year=2015,
        component="fuel",
    )

    # ------------------------------------------------------------------
    # 3️⃣   Obtain the 2016 incremental cost for a 1-cent-per-gallon increase
    # ------------------------------------------------------------------
    incremental_cost_2016_musd = get_one_cent_price_increase_impact(2016)

    # ------------------------------------------------------------------
    # 4️⃣   Convert that incremental cost into a percentage of the 2015 base
    # ------------------------------------------------------------------
    pct_increase = calculate_percentage(
        part=incremental_cost_2016_musd,
        whole=fuel_expense_2015_musd,
        precision=2,
    )

    answer = f"{pct_increase:.2f}%"  # ensure trailing percent sign & 2-decimal format

    # Persist the answer so the grading harness can pick it up
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
