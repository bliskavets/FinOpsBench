import argparse
from tools import get_expense_amount, compute_percent_change

CATEGORY = "information technology integration"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Step-1: retrieve the two yearly values via the dedicated DB abstraction tool
    value_2006 = get_expense_amount(CATEGORY, 2006)
    value_2007 = get_expense_amount(CATEGORY, 2007)

    # Step-2: feed those values into the provided arithmetic tool
    percent_change = compute_percent_change(value_2006, value_2007)

    # Step-3: round and present as a percentage string (single-decimal precision)
    answer = f"{round(percent_change, 1)}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()