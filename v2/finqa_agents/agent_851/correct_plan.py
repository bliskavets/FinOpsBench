import argparse
from tools import (
    get_carrying_amount_for_long_term_debt,
    get_fair_value_for_long_term_debt,
    compute_unrealized_gain,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step-1: fetch the 2006 carrying amount of long-term debt
    carrying_2006 = get_carrying_amount_for_long_term_debt(2006)

    # Step-2: fetch the 2006 fair value of long-term debt
    fair_2006 = get_fair_value_for_long_term_debt(2006)

    # Step-3: compute the unrealised gain (fair – carrying)
    unrealised_gain = compute_unrealized_gain(fair_2006, carrying_2006)

    # The question expects the numeric value as a string
    answer_str = str(unrealised_gain)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()