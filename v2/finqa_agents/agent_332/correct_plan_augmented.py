import argparse
from tools_augmented import (
    list_accruals_by_category,
    get_activity_amount,
    get_total_cash_paid,
)


def find_target_accrual_id() -> int:
    """Identify the accrual that corresponds to the fraud-loss reserve.

    Assumption: the target accrual is the *only* one whose category is
    "fraud".  Should there be multiple fraud accruals (unlikely in our
    generator), we simply take the first one returned.
    """
    fraud_accruals = list_accruals_by_category("fraud")
    if not fraud_accruals:
        raise RuntimeError("No accrual with category 'fraud' found.")

    # Each element is (accrual_id, description)
    return fraud_accruals[0][0]


def calculate_paid_percentage() -> str:
    """Compute the portion of the beginning balance that was paid in cash.

    Returns
    -------
    str
        Percentage with one decimal place and trailing percent sign, e.g.
        "52.9%".
    """
    accrual_id = find_target_accrual_id()

    beginning_balance = get_activity_amount(accrual_id, "balance at may 31 2012")
    total_payments = get_total_cash_paid(accrual_id)  # negative number (cash out-flow)

    cash_paid = abs(total_payments)
    percentage = cash_paid / beginning_balance * 100
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute portion of beginning balance paid in cash using augmented tool set."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer.")
    args = parser.parse_args()

    answer = calculate_paid_percentage()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
