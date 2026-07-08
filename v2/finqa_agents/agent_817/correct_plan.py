import argparse

# Import the public tools that the agent will later have access to.
from tools import (
    get_second_generation_leasing_costs,
    get_other_deferred_leasing_costs,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # -------------------------------------------------------------
    # Correct plan (hard-coded sequence, no agentic reasoning):
    #   1. Fetch 2015 second-generation leasing costs.
    #   2. Fetch 2015 other deferred leasing costs.
    #   3. Compute the percentage that the first value represents
    #      of the second (rounded to one decimal place with a '%').
    # -------------------------------------------------------------

    year_of_interest = 2015

    leasing_costs = get_second_generation_leasing_costs(year_of_interest)
    other_deferred = get_other_deferred_leasing_costs(year_of_interest)

    answer = calculate_percentage(leasing_costs, other_deferred)

    # Persist the answer so the evaluation harness can pick it up.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
