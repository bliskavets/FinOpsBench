import argparse

from tools import (
    get_average_diversification_benefit,
    compute_difference,
    round_to_int,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the change in average IB & Other VaR diversification benefit between 2010 and 2009."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be written."
    )
    args = parser.parse_args()

    # Step-1: fetch the two yearly values (in millions)
    benefit_2010 = get_average_diversification_benefit(2010)
    benefit_2009 = get_average_diversification_benefit(2009)

    # Step-2: compute the raw difference (2010 – 2009)
    raw_change = compute_difference(benefit_2010, benefit_2009)

    # Step-3: round to an integer (the result is already an integer but this
    # keeps the logic generic and utilises the tool set)
    change_rounded = round_to_int(raw_change)

    # Step-4: persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change_rounded))


if __name__ == "__main__":
    main()
