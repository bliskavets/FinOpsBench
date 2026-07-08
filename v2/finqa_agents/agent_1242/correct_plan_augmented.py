import argparse
from tools_augmented import (
    list_payment_buckets,
    bucket_label_to_id,
    get_sponsorship_payment,
    get_total_minimum_sponsorship_payments,
)

"""
correct_plan_augmented.py
=========================
Deterministic, step-by-step solution that uses ONLY the public tools
exposed in `tools_augmented.py` to answer the question:
    "What portion of the total future minimum sponsorship and other
     payments will be due in the next three years?"

High-level chain-of-thought encoded below:
1. Discover every bucket label that exists in the DB.
2. Keep only the labels that represent an individual calendar year –
   i.e. exactly four digits such as "2017" – and sort them
   chronologically.
3. Select the earliest three of those years: they correspond to the
   "next three years" that the question asks about (2017-2019).
4. For each of the three year-labels:
      a. Convert the label ➜ bucket_id via `bucket_label_to_id`.
      b. Retrieve the *minimum* sponsorship payment amount for that
         bucket via `get_sponsorship_payment`.
5. Sum the three amounts to get the numerator.
6. Fetch the grand total of minimum sponsorship payments via
   `get_total_minimum_sponsorship_payments` to serve as the denominator.
7. Compute the ratio, convert to a percentage, round to one decimal
   place and format as a string (e.g., "35.9%").
8. Write the answer to the path supplied via `--output`.
"""

def compute_percentage_next_three_years() -> str:
    # Step 1 – list all bucket labels
    bucket_labels = list_payment_buckets()

    # Step 2 – filter to *exact* 4-digit numeric years & sort
    year_ints = sorted(int(lbl) for lbl in bucket_labels if lbl.isdigit() and len(lbl) == 4)
    if len(year_ints) < 3:
        raise RuntimeError("Database does not have at least three single-year buckets")

    next_three_years = year_ints[:3]  # earliest three

    # Step 3 & 4 – translate to IDs and fetch amounts
    amount_next_three_years = 0
    for yr in next_three_years:
        bucket_id = bucket_label_to_id(str(yr))
        amt = get_sponsorship_payment(bucket_id, payment_type="minimum")
        amount_next_three_years += amt

    # Step 5 – total minimum payments
    total_min_payments = get_total_minimum_sponsorship_payments()

    # Step 6 – ratio ➜ percentage rounded to 1 decimal place
    percentage = round((amount_next_three_years / total_min_payments) * 100, 1)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute portion of minimum sponsorship payments due in next 3 years")
    parser.add_argument("--output", required=True, help="Path to file where the answer should be written")
    args = parser.parse_args()

    answer = compute_percentage_next_three_years()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
