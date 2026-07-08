import argparse

from tools_augmented import (
    get_years_with_allowance_type,
    get_total_allowance_for_year_and_type,
)

# ---------------------------------------------------------------------------
# The question we need to answer (same as in the basic env):
#   "what was total allowance for borrowed funds used during construction in
#    the table?"
#
# In the narrative the markdown table only covers fiscal years 2018, 2017 and
# 2016.  The augmented DB purposefully contains an *extra* 2019 record for the
# same allowance type to act as noise.  Hence the correct procedure is:
#   1. Discover which years have any "borrowed" allowances.
#   2. Restrict that set to the years listed in the original disclosure
#      (2016‒2018).
#   3. Aggregate the allowance amounts across *all* projects for each of those
#      years.
#   4. Sum the yearly totals to obtain the final answer.
# ---------------------------------------------------------------------------

ORIGINAL_TABLE_YEARS = {2018, 2017, 2016}


def main():
    parser = argparse.ArgumentParser(
        description="Compute answer using the augmented tool set (multi-hop)"
    )
    parser.add_argument(
        "--output", required=True, help="Path to file where the answer will be written"
    )
    args = parser.parse_args()

    # Step 1: retrieve all fiscal years that contain *any* borrowed allowance.
    all_years_with_borrowed = set(get_years_with_allowance_type("borrowed"))

    # Step 2: intersect with the years actually present in the disclosure table.
    relevant_years = sorted(all_years_with_borrowed.intersection(ORIGINAL_TABLE_YEARS))

    # Step 3: for each relevant year, compute the total borrowed allowance
    #         *aggregated across projects*.
    grand_total = 0
    for yr in relevant_years:
        yearly_total = get_total_allowance_for_year_and_type(yr, "borrowed")
        grand_total += yearly_total

    # Step 4: write out the result so the evaluation harness can compare.
    with open(args.output, "w") as fout:
        fout.write(str(grand_total))


if __name__ == "__main__":
    main()
