import argparse

# Import the public-facing tools that were exposed in tools.py
from tools import (
    calculate_growth_since_base,
    compute_ratio,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    BASE_YEAR = 2010
    TARGET_YEAR = 2013

    # ------------------------------------------------------------------
    # 1) Obtain the absolute growth numbers (two separate tool calls)
    # ------------------------------------------------------------------
    citi_growth = calculate_growth_since_base("citi", BASE_YEAR, TARGET_YEAR)
    sp500_growth = calculate_growth_since_base("sp500", BASE_YEAR, TARGET_YEAR)

    # ------------------------------------------------------------------
    # 2) Compute the ratio of those growth figures (third tool call)
    # ------------------------------------------------------------------
    ratio = compute_ratio(citi_growth, sp500_growth)

    # The expected format keeps three decimal places and omits the leading 0
    answer = f"{ratio:.3f}".lstrip("0")

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()