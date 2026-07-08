import argparse
from pathlib import Path

# Import the abstractions (tools) that talk to the underlying database
from tools import (
    get_fixed_income_assets_under_supervision,
    get_total_long_term_assets_under_supervision,
)


def compute_percentage(numerator: float, denominator: float) -> str:
    """Return the share of *numerator* in *denominator* as a rounded percentage string."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage computation is zero.")

    pct = round((numerator / denominator) * 100)  # round to the nearest whole percent
    return f"{pct}%"


def main(output_path: Path):
    """Pipeline implementing the *correct plan* for the given financial question.

    Steps:
        1. Use the dedicated tool to fetch 2015 fixed-income AUS (in billions).
        2. Use a second tool to fetch total long-term AUS for 2015 (in billions).
        3. Calculate the percentage share.
        4. Persist the final answer so it can be automatically graded.
    """

    YEAR_OF_INTEREST = 2015

    # Step 1 – obtain the data needed for the numerator
    fixed_income_2015 = get_fixed_income_assets_under_supervision(YEAR_OF_INTEREST)

    # Step 2 – obtain the data needed for the denominator
    total_long_term_2015 = get_total_long_term_assets_under_supervision(YEAR_OF_INTEREST)

    # Step 3 – compute the percentage share and format as required
    answer = compute_percentage(fixed_income_2015, total_long_term_2015)

    # Step 4 – write the answer
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Solve the financial question using defined tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    main(Path(args.output))