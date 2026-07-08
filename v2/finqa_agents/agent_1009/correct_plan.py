import argparse
from tools import get_afs_investment_average, get_afs_investment_period_end


def compute_ratio(period_end: float, average: float, decimals: int = 3) -> float:
    """Helper to compute the rounded ratio of two numbers."""
    if average == 0:
        raise ZeroDivisionError("Average value is zero; cannot divide by zero.")
    return round(period_end / average, decimals)


def main():
    parser = argparse.ArgumentParser(description="Compute the ratio of AFS investment securities (period-end / average) for 2017.")
    parser.add_argument("--output", required=True, help="Path where the answer should be stored as plain text")
    args = parser.parse_args()

    # --------------------------------------------------------
    # Step-1: fetch the required figures via the available tools
    # --------------------------------------------------------
    average_2017 = get_afs_investment_average(2017)
    period_end_2017 = get_afs_investment_period_end(2017)

    # --------------------------------------------------------
    # Step-2: calculate the desired ratio
    # --------------------------------------------------------
    ratio = compute_ratio(period_end_2017, average_2017, decimals=3)

    # --------------------------------------------------------
    # Step-3: write the result so that the evaluation harness can
    #         pick it up later.
    # --------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()