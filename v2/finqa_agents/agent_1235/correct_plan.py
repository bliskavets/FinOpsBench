import argparse

from tools import (
    get_reserve_amount_by_category,
    compute_percentage,
)


def solve(year: int = 2008) -> str:
    """Derive the requested percentage for the specified year using the available tools."""
    # Step-1: grab the two figures we need via the abstraction layer.
    extensions = get_reserve_amount_by_category(year, "extensions_discoveries_additions")
    ending_balance = get_reserve_amount_by_category(year, "end_of_year")

    # Step-2: compute the percentage (rounding handled inside the helper).
    percentage_str = compute_percentage(extensions, ending_balance, decimals=1)
    return percentage_str


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
