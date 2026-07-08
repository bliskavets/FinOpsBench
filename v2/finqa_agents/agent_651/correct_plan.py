import argparse

# Import the abstractions (tools) that were intentionally created to
# encapsulate database access and basic calculations.
from tools import (
    get_average_daily_earnings_at_risk,
    calculate_percent_change,
)


def main(output_path: str) -> None:
    """Derive the required answer – the percent change in average de@r
    from 2001 to 2002 – strictly by using the public tool API.
    The result is written as a string (e.g., "68.8%") to *output_path*.
    """
    # 1. Fetch the average Daily Earnings at Risk for both years via the tool.
    dear_2001 = get_average_daily_earnings_at_risk(2001)
    dear_2002 = get_average_daily_earnings_at_risk(2002)

    # 2. Compute the percent change using the dedicated calculation tool.
    pct_change = calculate_percent_change(dear_2001, dear_2002, precision=1)

    # 3. Persist the final answer in the expected format.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"{pct_change}%")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percent change in average Daily Earnings at Risk (de@r) from 2001 to 2002 using tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the computed answer will be stored.",
    )
    args = parser.parse_args()

    main(args.output)
