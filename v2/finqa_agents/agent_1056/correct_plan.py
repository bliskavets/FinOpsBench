import argparse
from pathlib import Path

# Import the high-level tools that abstract away the DB details
from tools import (
    get_intangible_asset_useful_life,
    compute_yearly_amortization_rate,
    format_rate_as_percentage,
)


def main(output_path: str):
    """Compute the yearly amortization rate for trademarks using the provided tools
    and write the result to *output_path*.
    """

    # 1. Retrieve the weighted-average useful life for the asset category
    useful_life_years = get_intangible_asset_useful_life("trademarks")

    # 2. Convert useful life into a yearly amortisation rate (as decimal)
    yearly_rate_decimal = compute_yearly_amortization_rate(useful_life_years)

    # 3. Format the decimal into a human-readable percentage string
    answer = format_rate_as_percentage(yearly_rate_decimal)

    # 4. Persist the answer so the evaluation harness can pick it up
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Derive amortisation rate for trademarks.")
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()
    main(args.output)
