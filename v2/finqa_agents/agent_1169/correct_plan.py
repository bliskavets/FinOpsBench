import argparse

from tools import get_gain_trading_days, get_loss_trading_days


def main():
    parser = argparse.ArgumentParser(
        description="Compute the excess of gain days over loss days for a given year using provided tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    parser.add_argument(
        "--year", type=int, default=2009, help="Calendar year for which the calculation should be performed"
    )
    args = parser.parse_args()

    # Retrieve the required numbers through the abstraction tools
    gains = get_gain_trading_days(args.year)
    losses = get_loss_trading_days(args.year)

    if gains is None or losses is None:
        raise ValueError(f"Required data for year {args.year} not found in database.")

    difference = gains - losses  # Positive if more gain days than loss days

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()
