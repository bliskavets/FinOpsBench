import argparse

from tools import (
    get_cumulative_return,
    calculate_difference,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-by-step (human) reasoning re-implemented in code
    # ------------------------------------------------------------------
    # 1. Retrieve the cumulative total return for each entity at 12-31-2007
    smith_return = get_cumulative_return("a o smith corp", "2007-12-31")
    sp600_return = get_cumulative_return("s&p smallcap 600 index", "2007-12-31")

    # 2. Calculate the difference (A.O. Smith – S&P SmallCap 600)
    diff = calculate_difference(smith_return, sp600_return)

    # 3. Format that numeric difference as a percentage string
    answer_str = format_percentage(diff)

    # 4. Persist the result for the evaluation harness
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()