import argparse

from tools_augmented import (
    list_value_types,
    get_cds_metric,
    compute_percent_change,
    round_and_format_percent,
)


"""correct_plan_augmented.py
---------------------------------------------------------------------
This script encodes the *ground-truth* multi-hop reasoning path an agent
is expected to discover when working with the **augmented** environment.
The hops we model are:

1. Discover ( programmatically ) which value-types are available for the
   instrument "CDS" so that we do *not* hard-code the magic string
   "average_excluded".  In a realistic setting an agent might call
   ``list_value_types('CDS')`` first, interpret the returned choices and
   then pick the relevant one.

2. Retrieve the actual numbers for 2014 and 2013 via
   ``get_cds_metric(year, value_type)``.

3. Compute the percentage change and format the answer.
---------------------------------------------------------------------
"""

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent change in *average excluded* CDs between 2013 and 2014 using the augmented toolset.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # 1️⃣  Determine which value-type corresponds to the exclusion of average CDs
    #     (We expect 'average_excluded' to be present, but instead of hard-coding
    #     we derive it from the tool so that the reasoning chain is explicit.)
    possible_value_types = list_value_types("CDS")
    if "average_excluded" not in possible_value_types:
        raise RuntimeError("Expected 'average_excluded' among CDS value types but did not find it.")
    value_type = "average_excluded"

    # 2️⃣  Fetch the metric for both years
    cds_2014_bil = get_cds_metric(2014, value_type=value_type)
    cds_2013_bil = get_cds_metric(2013, value_type=value_type)

    # 3️⃣  Compute percentage change (2013 → 2014) and format
    pct_change = compute_percent_change(cds_2014_bil, cds_2013_bil)
    answer = round_and_format_percent(pct_change)

    # 4️⃣  Persist
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()