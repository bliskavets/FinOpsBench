import argparse
from tools import (
    get_aro_balance_million,
    subtract_values,
    convert_millions_to_dollars,
)

"""
correct_plan.py
----------------
This script implements the **ground-truth reasoning chain** for the task:
    "What was the change in asset retirement obligations between 2002 and 2003?"

It deliberately solves the problem *only* by calling the public tools that an
agent will also have access to.  The logical steps are:

1. Fetch the Asset Retirement Obligation (ARO) liability balances (in millions
   of USD) for the years 2002 and 2003 using ``get_aro_balance_million``.
2. Compute the difference (2003 ‑ 2002) in millions with ``subtract_values``.
3. Convert the resulting amount from millions to absolute dollars via
   ``convert_millions_to_dollars``.
4. Persist the final integer answer to the path supplied by ``--output``.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1 – obtain the balances (in millions)
    bal_2003_mil = get_aro_balance_million(2003)
    bal_2002_mil = get_aro_balance_million(2002)

    # Step 2 – compute the change (still in millions)
    change_mil = subtract_values(bal_2003_mil, bal_2002_mil)

    # Step 3 – convert to absolute dollars
    change_dollars = convert_millions_to_dollars(change_mil)

    # Step 4 – output
    with open(args.output, "w") as f:
        f.write(str(change_dollars))


if __name__ == "__main__":
    main()
