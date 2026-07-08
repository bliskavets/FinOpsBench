import argparse
from pathlib import Path

# Import the high-level abstractions exposed for the agent / solver
from tools import (
    list_years_with_intangible_assets,
    get_intangible_assets_amount,
    calculate_average,
)


def main():
    parser = argparse.ArgumentParser(
        description="Determine the average (in thousands) of total intangible assets for 2011 and 2012."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the final answer should be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Discover which years have data.
    # ------------------------------------------------------------------
    available_years = list_years_with_intangible_assets()

    # We only care about 2011 and 2012, but performing the filtering at
    # runtime makes the plan robust if extra decoy years are present in the
    # database (as will happen in the augmented environment).
    target_years = [year for year in available_years if year in (2011, 2012)]
    if len(target_years) != 2:
        raise RuntimeError(
            "Could not find both 2011 and 2012 records in the intangible_assets table."
        )

    # ------------------------------------------------------------------
    # Step 2 – Retrieve the monetary amount for each target year.
    # ------------------------------------------------------------------
    amounts = []
    for year in target_years:
        amount = get_intangible_assets_amount(year)
        if amount is None:
            raise RuntimeError(f"Missing amount for year {year} in database.")
        amounts.append(amount)

    # ------------------------------------------------------------------
    # Step 3 – Compute the arithmetic mean of the two years.
    # ------------------------------------------------------------------
    average_value = calculate_average(amounts)

    # ------------------------------------------------------------------
    # Step 4 – Persist the result as a plain string.
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(str(average_value), encoding="utf-8")


if __name__ == "__main__":
    main()
