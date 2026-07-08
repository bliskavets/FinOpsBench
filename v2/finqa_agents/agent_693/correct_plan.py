import argparse
from pathlib import Path

# Import the abstractions ("tools") that sit on top of the database
from tools import (
    get_statutory_capital_surplus,
    get_statutory_net_income,
    compute_income_to_capital_ratio,
)


def main(output_path: Path):
    """Compute the 2009 income-to-capital ratio for Bermuda subsidiaries using the provided tools."""

    region = "Bermuda"
    year = 2009

    # 1. Retrieve raw figures via database-backed tools
    capital_surplus = get_statutory_capital_surplus(region, year)
    net_income = get_statutory_net_income(region, year)

    # 2. Compute the ratio (formatted as a percentage string)
    ratio_str = compute_income_to_capital_ratio(net_income, capital_surplus, as_string=True)

    # 3. Persist the answer for the evaluator
    with open(output_path, "w") as f:
        f.write(ratio_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Solve the task using predefined tools and write the answer.")
    parser.add_argument("--output", required=True, help="File where the answer string will be written.")
    args = parser.parse_args()

    main(Path(args.output))
