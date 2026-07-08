import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Correct Plan (Augmented Environment)
# ---------------------------------------------------------------------------
# This script demonstrates how the *intended* reasoning chain should look once
# the environment has been augmented with extra tables and tools.  The logic
# purposely touches several tools so that the solution is discoverable only
# after composing multiple calls.
# ---------------------------------------------------------------------------

from tools_augmented import (
    list_available_years,
    get_asset_classes_by_top_category,
    get_average_aus,
    get_total_long_term_aus,
    compute_percentage,
)

def solve(year: int) -> str:
    """Compute the share of *fixed-income* AUS in *total long-term* AUS."""

    # 1) Verify that the requested year is present in the database.
    if year not in list_available_years():
        raise ValueError(f"Year {year} is not available in the database.")

    # 2) Discover which asset-class names are part of the LONG-TERM bucket.
    #    (Not strictly necessary for humans, but demonstrates a hop an agent
    #    would need to perform when it does not know the precise asset names.)
    long_term_assets = get_asset_classes_by_top_category("long-term")
    if "fixed income" not in long_term_assets:
        raise RuntimeError("Database schema changed – 'fixed income' not tagged as long-term.")

    # 3) Retrieve the *average* AUS figure for fixed income (numerator).
    fixed_income_aus = get_average_aus(year, "fixed income")

    # 4) Retrieve the *total long-term* AUS figure (denominator).
    total_long_term_aus = get_total_long_term_aus(year)

    # 5) Convert to percentage using the provided helper.
    return compute_percentage(fixed_income_aus, total_long_term_aus)


def main(output_path: Path):
    YEAR_OF_INTEREST = 2015
    answer = solve(YEAR_OF_INTEREST)

    # Persist so the autograder can pick it up
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the required percentage using augmented tools.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    main(Path(args.output))
