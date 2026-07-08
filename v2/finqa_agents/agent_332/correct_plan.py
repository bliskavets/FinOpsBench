import argparse

from tools import get_activity_amount


def calculate_paid_percentage() -> str:
    """Compute the portion of the beginning accrual balance that was paid in cash.

    Returns
    -------
    str
        Percentage formatted with one decimal place and a trailing percent sign,
        e.g. "52.9%".
    """
    # 1. Retrieve required figures from the tool layer (database abstraction)
    beginning_balance = get_activity_amount("balance at may 31 2012")  # positive number
    payments_value = get_activity_amount("payments")  # negative (cash out-flow)

    # 2. Convert payments to absolute cash paid amount
    cash_paid = abs(payments_value)

    # 3. Calculate percentage
    percentage = cash_paid / beginning_balance * 100

    # 4. Format with one decimal place
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute portion of the beginning balance of accrual for fraud losses that was paid in cash."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    answer = calculate_paid_percentage()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
