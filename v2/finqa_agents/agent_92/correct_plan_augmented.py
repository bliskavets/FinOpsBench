import argparse

from tools_augmented import (
    get_income_statement_amount,
    get_eps_value,
    calculate_weighted_avg_shares,
)


def derive_outstanding_shares(year: int = 2005) -> float:
    """Derive weighted-average shares outstanding for the given fiscal year.

    Steps (all rely on abstracted helper tools):
        1. Retrieve the *reported* Net Income (in millions).
        2. Retrieve the *reported* Basic EPS (USD/share).
        3. Compute shares = Net Income / EPS, rounded to one decimal place.
    """

    net_income_mil = get_income_statement_amount(
        year=year, line_item="Net Income", presentation="reported"
    )
    basic_eps = get_eps_value(year=year, eps_type="basic", presentation="reported")

    shares_outstanding_mil = calculate_weighted_avg_shares(net_income_mil, basic_eps)
    return shares_outstanding_mil



def main():
    parser = argparse.ArgumentParser(
        description="Compute weighted-average shares outstanding using augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File to write the answer into")
    parser.add_argument(
        "--year", type=int, default=2005, help="Fiscal year to evaluate (default: 2005)"
    )
    args = parser.parse_args()

    result = derive_outstanding_shares(args.year)

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(result))


if __name__ == "__main__":
    main()