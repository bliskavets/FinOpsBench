import argparse
from tools import get_noninterest_income_for_year, add_numbers

"""correct_plan.py

This script demonstrates the reference (gold) reasoning chain that an
agent is expected to follow by invoking the available tools.  It
fetches the non-interest-income figures for the two required years
independently and then adds them to obtain the final answer.

The result is written to the path supplied via --output.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1. Obtain the individual values via the dedicated database abstraction tool
    income_2013 = get_noninterest_income_for_year(2013)
    income_2012 = get_noninterest_income_for_year(2012)

    # 2. Combine them using the arithmetic helper tool so the agent must perform
    #    an additional reasoning hop rather than simple direct retrieval.
    total_income = add_numbers([income_2013, income_2012])

    # 3. Persist the answer as a plain string (no extra whitespace)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_income))


if __name__ == "__main__":
    main()