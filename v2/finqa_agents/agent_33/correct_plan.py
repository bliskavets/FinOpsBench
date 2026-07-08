import argparse
from tools import (
    list_expense_items_for_year,
    get_expense_value,
)

def compute_ratio_for_2015() -> str:
    """Compute the ratio of defined benefit plan income to
    defined-benefit-plan recognition of actuarial losses for 2015.
    The ratio is computed as:
        income_2015 / abs(actuarial_loss_2015)
    The result is returned as a string formatted with two decimal places.
    """

    target_year = 2015

    # ------------------------------------------------------------------
    # 1. Discover which expense items exist for 2015 (one hop).
    # ------------------------------------------------------------------
    items_2015 = [name.lower() for name in list_expense_items_for_year(target_year)]

    # Ensure that the required items are actually present so that if the
    # schema ever changes the error will surface clearly.
    income_key = "defined benefit plan income"
    loss_key = "defined benefit plan recognition of actuarial losses"

    if income_key not in items_2015 or loss_key not in items_2015:
        raise ValueError("Required expense items not found for 2015 in the database.")

    # ------------------------------------------------------------------
    # 2. Retrieve the numeric values for the two items (second hop).
    # ------------------------------------------------------------------
    income_2015 = get_expense_value(income_key, target_year)
    loss_2015 = get_expense_value(loss_key, target_year)

    # ------------------------------------------------------------------
    # 3. Compute the ratio using the absolute value of the loss figure.
    # ------------------------------------------------------------------
    if loss_2015 == 0:
        raise ZeroDivisionError("Actuarial loss value for 2015 is zero; ratio undefined.")

    ratio = income_2015 / abs(loss_2015)

    # Format to two decimal places as required by the sample answer.
    return f"{ratio:.2f}"


def main():
    parser = argparse.ArgumentParser(description="Compute the required ratio for the corporate-expense scenario.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written.")
    args = parser.parse_args()

    answer = compute_ratio_for_2015()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # Also return the answer for potential programmatic use.
    return answer


if __name__ == "__main__":
    main()
