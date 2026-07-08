import argparse
from tools import get_cumulative_return, compute_percentage_ratio

TARGET_YEAR = 2012
STATE_STREET_ENTITY = "state street corporation"
SP500_ENTITY = "s&p 500 index"


def main(output_path: str):
    """Compute the requested percentage and write it to `output_path`."""

    # 1) Obtain cumulative shareholder return for State Street in 2012
    state_street_return = get_cumulative_return(STATE_STREET_ENTITY, TARGET_YEAR)

    # 2) Obtain cumulative shareholder return for S&P 500 index in 2012
    sp500_return = get_cumulative_return(SP500_ENTITY, TARGET_YEAR)

    # 3) Compute the percentage ratio (rounded to nearest whole number)
    answer = compute_percentage_ratio(state_street_return, sp500_return)

    # 4) Persist the answer
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan to solve the shareholder return question.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
