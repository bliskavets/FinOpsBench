import argparse
from tools_augmented import (
    list_continents,
    list_child_regions,
    get_wholesale_doors_for_region,
    get_official_total_wholesale_doors,
    compute_percentage,
)

"""correct_plan_augmented.py

This file contains an *executable* reference solution that shows one valid
multi-hop reasoning chain that a competent agent could follow when working with
`tools_augmented.py`.

Although the quickest path would be to call `get_wholesale_doors_for_region`
for "The Americas" directly and then `get_official_total_wholesale_doors`, the
code below purposefully takes two exploratory hops (enumerating continents and
then drilling down to the Americas) to document a richer solution trajectory.
"""


def solve(as_of_date: str = "2014-03-29") -> str:
    """Return the requested percentage as a string (e.g., "56%")."""

    # ------------------------------------------------------------------
    # 1) Discover available continents (not strictly required but mimics
    #    a realistic exploration step).
    # ------------------------------------------------------------------
    continents = list_continents()
    # We know from the narrative the relevant continent is "Americas".
    americas_name = None
    for c in continents:
        if c.lower() == "americas":
            americas_name = c
            break
    if americas_name is None:
        raise RuntimeError("Could not find 'Americas' in continent list – DB corruption?")

    # ------------------------------------------------------------------
    # 2) Enumerate top-level regions under the Americas continent.  This
    #    returns names such as "The Americas", which is the aggregate row
    #    we ultimately need.
    # ------------------------------------------------------------------
    child_regions = list_child_regions(americas_name)
    the_americas_region = None
    for r in child_regions:
        if r.lower() == "the americas":
            the_americas_region = r
            break
    if the_americas_region is None:
        raise RuntimeError("Aggregate region 'The Americas' not found under continent 'Americas'.")

    # ------------------------------------------------------------------
    # 3) Fetch the wholesale door count for the aggregate Americas region.
    # ------------------------------------------------------------------
    americas_doors = get_wholesale_doors_for_region(the_americas_region, as_of_date)

    # ------------------------------------------------------------------
    # 4) Fetch the *official* worldwide total (stated by management).
    # ------------------------------------------------------------------
    total_doors = get_official_total_wholesale_doors(as_of_date)

    # ------------------------------------------------------------------
    # 5) Compute and format the percentage, rounding to the nearest whole
    #    number as is standard in the 10-K.
    # ------------------------------------------------------------------
    percentage_str = compute_percentage(americas_doors, total_doors)
    return percentage_str


def main(output_path: str):
    answer = solve()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Reference solution for percentage of wholesale doors located in the Americas (augmented DB).",
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()
    main(args.output)