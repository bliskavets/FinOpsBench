import argparse

from tools_augmented import (
    get_year_id,
    get_transaction_type_id,
    get_annual_metric_amount,
)

"""
correct_plan_augmented.py

Reference implementation (ground-truth) for the augmented environment.
It calculates the change in proceeds from new securitizations between the
calendar years 2007 and 2008 using ONLY the public tools exposed in
``tools_augmented.py``.  The path is intentionally multi-hop:

1. Resolve calendar years 2007 and 2008 to their internal ``year_id``
   values (tool: ``get_year_id``).
2. Resolve the human label "proceeds from new securitizations" to the
   internal ``transaction_types.type_id`` (tool: ``get_transaction_type_id``).
3. Fetch the annual metric (in billions) for each (year_id, type_id)
   combination (tool: ``get_annual_metric_amount``).
4. Compute the arithmetic difference (2008 − 2007) and format the number.
"""


TARGET_METRIC_NAME = "proceeds from new securitizations"
YEAR_A = 2008
YEAR_B = 2007  # baseline year (value will be subtracted)


def compute_change() -> float:
    """Return the change in proceeds (YEAR_A minus YEAR_B) in billions."""
    # 1. Map calendar years to surrogate keys
    year_id_a = get_year_id(YEAR_A)
    year_id_b = get_year_id(YEAR_B)
    if year_id_a is None or year_id_b is None:
        raise ValueError("One of the calendar years is missing from DB")

    # 2. Map metric label to its surrogate key
    type_id = get_transaction_type_id(TARGET_METRIC_NAME)
    if type_id is None:
        raise ValueError(f"Transaction type '{TARGET_METRIC_NAME}' not found in DB")

    # 3. Retrieve annual aggregate figures
    amount_a = get_annual_metric_amount(year_id_a, type_id)
    amount_b = get_annual_metric_amount(year_id_b, type_id)
    if amount_a is None or amount_b is None:
        raise ValueError("Metric amounts missing in DB; cannot compute answer")

    # 4. Compute the difference and normalise to 1-decimal precision
    change = round(amount_a - amount_b, 1)
    return change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path where answer will be written")
    args = parser.parse_args()

    change = compute_change()
    # Render as compact string, e.g. "-9.3" (avoid trailing .0)
    answer_str = str(int(change)) if change == int(change) else str(change)

    with open(args.output, "w") as fp:
        fp.write(answer_str)


if __name__ == "__main__":
    main()
