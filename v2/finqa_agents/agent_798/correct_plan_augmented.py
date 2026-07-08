import argparse
from tools_augmented import (
    find_obligation_id,
    get_obligation_master_data,
    get_bucket_amount,
)


def compute_debt_balance_after_one_year() -> int:
    """Follow the multi-hop path across the augmented DB schema to obtain
    the requested figure.

    Steps:
      1. Resolve the internal obligation_id for the obligation named
         "long-term debt" (first hop).
      2. Read the master record to obtain the current *total* amount outstanding
         (second hop).
      3. Retrieve the amount scheduled to be repaid within the next 12 months –
         bucket label "LT1Y" (third hop).
      4. Subtract the upcoming repayment from the current total to yield the
         projected balance after one year, assuming no additional debt is
         raised and all payments are made as planned.
    """
    obligation_name = "long-term debt"

    # Hop 1: translate human-readable name → numeric id
    obligation_id = find_obligation_id(obligation_name)

    # Hop 2: fetch total outstanding amount
    master_data = get_obligation_master_data(obligation_id)
    total_outstanding = master_data["total_amt"]

    # Hop 3: fetch the <1-year repayment bucket
    payment_within_1y = get_bucket_amount(obligation_id, "LT1Y")

    return total_outstanding - payment_within_1y


def main():
    parser = argparse.ArgumentParser(
        description="Compute projected balance of long-term debt after one year"
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = compute_debt_balance_after_one_year()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
