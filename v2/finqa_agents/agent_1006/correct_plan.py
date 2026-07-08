import argparse
from tools import (
    get_cash_flow_amount,
    absolute_value,
    compute_ratio,
)


def main():
    # Step-1: pull 2005 figures from the synthetic database via the provided tools
    investing_2005_signed = get_cash_flow_amount(
        2005, "cash used in investing activities"
    )
    financing_2005_signed = get_cash_flow_amount(
        2005, "cash used in financing activities"
    )

    # Step-2: convert to magnitudes because the table stores them as negatives
    investing_2005 = absolute_value(investing_2005_signed)
    financing_2005 = absolute_value(financing_2005_signed)

    # Step-3: compute the requested ratio (investing ÷ financing) rounded to 2 dp
    ratio = compute_ratio(investing_2005, financing_2005)

    # Return as string so that the test harness can compare easily
    return f"{ratio:.2f}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=False, help="File to write the answer to")
    args = parser.parse_args()

    answer_str = main()
    print(answer_str)

    if args.output:
        with open(args.output, "w") as f:
            f.write(answer_str)
