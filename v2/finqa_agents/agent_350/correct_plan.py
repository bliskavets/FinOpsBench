import argparse

from tools import (
    get_foreign_currency_net_assets_fair_value,
    get_foreign_currency_net_assets_percentage_of_total,
)


def compute_total_net_assets(year: int) -> float:
    """Given a year, compute the company’s total net assets (in millions USD).

    The relationship provided in the scenario is:
        fair_value_of_foreign_currency_net_assets = (percentage / 100) * total_net_assets

    Rearranged:
        total_net_assets = fair_value / (percentage / 100)
    """
    fair_value_mil = get_foreign_currency_net_assets_fair_value(year)
    percentage = get_foreign_currency_net_assets_percentage_of_total(year)

    if percentage == 0:
        raise ValueError("Percentage of total net assets cannot be zero.")

    return fair_value_mil / (percentage / 100.0)


def main():
    parser = argparse.ArgumentParser(
        description="Calculate total net assets for a given year using provided tools and write to --output file."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # We need the 2008 figure according to the question
    total_assets_2008 = compute_total_net_assets(2008)

    # Format to one decimal place to match reference answer style
    answer_str = f"{total_assets_2008:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
