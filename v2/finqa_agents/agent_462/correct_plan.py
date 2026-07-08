import argparse
from pathlib import Path

# Import the tool layer built in step-3
from tools import (
    get_rental_expense,
    percentage_change,
)

def main():
    parser = argparse.ArgumentParser(description="Compute % change in rental expenses from 2016 to 2017 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to file where the answer string will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: retrieve the two individual rental-expense figures via tool
    # ------------------------------------------------------------------
    expense_2016 = get_rental_expense(2016)
    expense_2017 = get_rental_expense(2017)

    if expense_2016 is None or expense_2017 is None:
        raise RuntimeError("Required rental-expense data missing from DB; cannot proceed.")

    # ------------------------------------------------------------------
    # Step-2: compute the percentage change via helper tool
    # ------------------------------------------------------------------
    pct_change = percentage_change(expense_2016, expense_2017)

    # According to the disclosure conventions used in the scenario, we round
    # the resulting percentage to the nearest whole number and add a percent
    # sign so that the agent’s answer is easily verifiable.
    answer_str = f"{round(pct_change)}%"

    # ------------------------------------------------------------------
    # Step-3: persist answer for the evaluation harness
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()