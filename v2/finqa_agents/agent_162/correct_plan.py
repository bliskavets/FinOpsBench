import argparse

from tools import get_avg_daily_var


def solve_question() -> str:
    """Determine whether 2016 average daily VaR for interest-rate risk exceeded equity-price risk.

    Returns
    -------
    str
        "yes" if the VaR for the interest-rates category is strictly greater
        than that for the equity-prices category for the 2016 fiscal year,
        otherwise "no".
    """
    year = 2016
    interest_var = get_avg_daily_var("interest rates", year)
    equity_var = get_avg_daily_var("equity prices", year)

    return "yes" if interest_var > equity_var else "no"


def main():
    parser = argparse.ArgumentParser(description="Compute answer for VaR comparison question.")
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    answer = solve_question()
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()