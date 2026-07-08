import argparse
from pathlib import Path

# Import augmented toolset that abstracts over the richer DB schema
from tools_augmented import (
    get_category_id,
    get_year_id,
    get_payment_amount,
    get_total_metric,
)


def compute_percentage_for_2016_capital_lease() -> str:
    """Return the percentage of total future minimum lease payments that is
    scheduled for 2016 under the *capital_lease* category.

    The calculation follows these logical hops (mirroring how an agent would
    have to use the tools):
      1. Resolve the internal ID of the relevant lease category ("capital_lease").
      2. Resolve the internal ID of the calendar bucket label ("2016").
      3. Retrieve the payment amount for that (category, year) pair.
      4. Retrieve the summary metric *total_minimum_lease_payments* for the
         same category.
      5. Compute the ratio and round to the nearest whole percent, formatting
         with a trailing percent sign.
    """
    # Step 1 – category ID
    cap_cat_id = get_category_id("capital_lease")

    # Step 2 – year ID
    yr_2016_id = get_year_id("2016")

    # Step 3 – granular cash flow
    payment_2016_thous = get_payment_amount(cap_cat_id, yr_2016_id)

    # Step 4 – denominator (category total)
    total_min_thous = get_total_metric(cap_cat_id, "total_minimum_lease_payments")

    # Step 5 – compute & format percentage
    pct = round((payment_2016_thous / total_min_thous) * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the answer for the augmented synthetic-finance QA task."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = compute_percentage_for_2016_capital_lease()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
