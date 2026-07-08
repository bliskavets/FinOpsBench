import argparse
from tools import (
    get_interest_rate_notional,
    get_total_notional,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step-1: fetch the 2012 interest-rate contract notional amount (in millions)
    interest_notional_2012 = get_interest_rate_notional(2012)

    # Step-2: fetch the 2012 total notional amount across all derivatives (in millions)
    total_notional_2012 = get_total_notional(2012)

    # Step-3: compute the percentage share of interest-rate contracts
    percent_interest = calculate_percentage(interest_notional_2012, total_notional_2012)

    # Step-4: format to one decimal place followed by a percent sign, per reporting convention
    answer = f"{percent_interest:.1f}%"

    # Write answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
