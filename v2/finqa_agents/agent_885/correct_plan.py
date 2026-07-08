import argparse

from tools import (
    get_weighted_average_useful_life,
    compute_straight_line_amortization_percentage,
)


def main():
    """Derive the answer using the available high-level tools."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step-1: fetch the weighted-average useful life for the required asset class
    useful_life_years = get_weighted_average_useful_life("purchased technology")

    # Step-2: convert the useful life into the straight-line annual amortisation percentage
    answer = compute_straight_line_amortization_percentage(useful_life_years)

    # Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
