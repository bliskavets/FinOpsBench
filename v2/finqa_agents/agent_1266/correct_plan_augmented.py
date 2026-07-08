import argparse
from tools_augmented import (
    list_obligation_categories,
    is_category_included_in_total,
    get_obligation_amount,
    get_reported_total_commitments,
    calculate_percentage,
)


###############################################################################
# Correct plan (augmented DB version)
###############################################################################
# The question we have to answer:
#   "In 2016 what percentage of total future minimum commitments under
#    existing non-cancelable operating leases and purchase obligations is
#    represented by lease obligations?"
#
# High-level reasoning chain for the augmented toolset:
#   1. Identify which obligation categories are included in the company’s
#      published “total future minimum commitments” figure.  We do this via
#      list_obligation_categories(included_only=True).
#   2. Ensure that the category we care about ("lease") is indeed part of that
#      set.  This is a sanity-check using is_category_included_in_total().
#   3. Fetch the lease-obligation amount for 2016 with get_obligation_amount().
#   4. Fetch the reported total commitments for 2016 with
#      get_reported_total_commitments().  (We could also reconstruct the total
#      using sum_included_obligations, but the stored total is simpler.)
#   5. Compute the percentage that the lease amount represents of the total
#      using calculate_percentage(), rounding to the nearest whole percent as
#      the disclosure does.
#
# The final answer should be the string "12%".
###############################################################################

year_of_interest = "2016"


def solve_question() -> str:
    """Carry out the multi-step plan using the public tools and return answer."""

    # Step 1 – obtain the set of categories that flow into the published total
    included_categories = list_obligation_categories(included_only=True)

    # (optional) Sanity-check that "lease" is part of that core set.
    if "lease" not in included_categories or not is_category_included_in_total("lease"):
        raise RuntimeError("Lease obligations are unexpectedly excluded from the reported totals.")

    # Step 2 – numeric figures for 2016
    lease_amt_2016 = get_obligation_amount(year_of_interest, "lease")  # in millions
    total_amt_2016 = get_reported_total_commitments(year_of_interest)     # in millions

    # Step 3 – compute the percentage; round to whole percent per footnote
    answer = calculate_percentage(lease_amt_2016, total_amt_2016, precision=0)

    return answer  # e.g. "12%"


def main():
    parser = argparse.ArgumentParser(description="Compute requested percentage using augmented toolset.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    result = solve_question()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)


if __name__ == "__main__":
    main()