import argparse
from typing import List

# Import augmented toolset
from tools_augmented import (
    get_obligation_id,
    list_period_codes,
    get_payment_amount,
    compute_sum,
    compute_percentage,
)


def generate_answer() -> str:
    """Derive the requested percentage using ONLY the public tools exposed in
    tools_augmented.py.

    Multi-hop reasoning chain:
    1. Obtain the internal surrogate key for the obligation name
       "operating leases" so we can query the fact table.
    2. Retrieve the canonical list of period buckets to know which buckets
       exist (this keeps the logic schema-driven instead of hard-coding the
       bucket names).
    3. For every period bucket, pull the amount scheduled for the selected
       obligation; accumulate these into a list.
    4. Compute the total amount via the arithmetic helper ``compute_sum``.
    5. Isolate the amount in the bucket "less_than_1_year" to serve as the
       numerator.
    6. Finally, compute the percentage using the helper ``compute_percentage``.
    """

    # 1. Locate obligation_id for "operating leases"
    obligation_id = get_obligation_id("operating leases")
    if obligation_id is None:
        raise RuntimeError("Could not find obligation id for 'operating leases'.")

    # 2. Discover all period buckets defined in the DB
    periods: List[str] = list_period_codes()
    if not periods:
        raise RuntimeError("No period codes returned from the database.")

    # 3. Fetch per-bucket amounts for the selected obligation
    bucket_amounts = {}
    for period in periods:
        amt = get_payment_amount(obligation_id, period)
        if amt is not None:
            bucket_amounts[period] = amt

    if not bucket_amounts:
        raise RuntimeError("No payment data found for operating leases.")

    # 4. Compute total across all buckets using the provided helper
    total_amount = compute_sum(list(bucket_amounts.values()))

    # 5. Pull the <1 year amount specifically
    lt_one_year_amount = bucket_amounts.get("less_than_1_year")
    if lt_one_year_amount is None:
        raise RuntimeError("<1 year bucket missing from data set.")

    # 6. Calculate the percentage and format as a string
    answer = compute_percentage(lt_one_year_amount, total_amount, round_to=0)
    return answer


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Execute the correct augmented plan and write the answer.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = generate_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
