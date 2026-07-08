import argparse

from tools_augmented import (
    get_lease_type_id,
    get_year_label_id,
    get_lease_payment_amount,
    compute_percentage,
)


def derive_current_operating_lease_liability_portion() -> str:
    """Follow a multi-hop retrieval through the augmented schema to obtain
    the percentage of operating-lease obligations that are *current* (i.e.
    due within the next fiscal year).

    Steps
    -----
    1. Look up the numeric primary-key for the lease type "operating".
    2. Look up the year-label IDs for both "2010" (current portion) and
       "total minimum lease payments" (denominator).
    3. Fetch the monetary amounts (in millions of dollars) for those
       (lease_type_id, year_label_id) combinations.
    4. Compute the percentage using the helper utility.
    """

    # Step 1 – translate the human-readable lease type into its ID.
    op_lease_type_id = get_lease_type_id("operating")

    # Step 2 – translate the two required year labels into their IDs.
    yl_current_id = get_year_label_id("2010")
    yl_total_id = get_year_label_id("total minimum lease payments")

    # Step 3 – retrieve the actual figures from the lease_payment table.
    current_due_mn = get_lease_payment_amount(op_lease_type_id, yl_current_id)
    total_mn = get_lease_payment_amount(op_lease_type_id, yl_total_id)

    # Step 4 – turn the ratio into a nicely formatted percentage string.
    return compute_percentage(current_due_mn, total_mn, decimals=1)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the portion of 2009 operating leases that are current liabilities using augmented tools."\
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = derive_current_operating_lease_liability_portion()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()