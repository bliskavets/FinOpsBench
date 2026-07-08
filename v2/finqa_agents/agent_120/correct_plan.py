import argparse
from pathlib import Path

from tools import (
    get_net_sales,
    get_income_before_interest_and_taxes,
    calculate_percentage,
)


def compute_operating_margin(year: int) -> str:
    """Return formatted operating margin (EBIT / Net Sales) for the given year."""
    net_sales = get_net_sales(year)
    ebit = get_income_before_interest_and_taxes(year)

    # We want a whole-number percentage as shown in the narrative ("8%")
    margin_pct = calculate_percentage(ebit, net_sales, precision=0)
    return f"{int(margin_pct)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute operating margin for 2002 using provided tools")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    answer = compute_operating_margin(2002)

    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
