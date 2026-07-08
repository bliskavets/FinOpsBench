import argparse
from typing import List

# Import the public tools we created in `tools.py`.
from tools import (
    list_contractual_obligation_categories,
    get_payments_due_less_than_one_year_for_category,
    get_total_payments_for_category,
)


def compute_percentage() -> str:
    """Compute the percentage of payments due in <1 year relative to the
    overall contractual-obligations total.

    The function relies **only** on the high-level tools exposed in
    `tools.py`, so that the same reasoning steps an agent must perform are
    exercised here as well.
    """

    # 1. Ask the database for the list of all categories.
    categories: List[str] = list_contractual_obligation_categories()

    # 2. For every category, fetch the two relevant figures via the public
    #    tool functions.
    payments_lt_1y = 0  # sum of payments due in <1 year (in millions)
    payments_total = 0  # sum of total payments (in millions)

    for cat in categories:
        lt1 = get_payments_due_less_than_one_year_for_category(cat)
        tot = get_total_payments_for_category(cat)

        # Defensive programming: if a category was unexpectedly missing data we
        # skip it.  (This should not happen in the provided synthetic DB.)
        if lt1 is None or tot is None:
            continue

        payments_lt_1y += lt1
        payments_total += tot

    # 3. Compute the percentage.  We follow the human answer’s formatting: one
    #    decimal place followed by the percent sign.
    percentage = payments_lt_1y / payments_total * 100.0
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    answer = compute_percentage()

    # Persist the answer so that the benchmark harness can compare it with the
    # agent’s output later.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
