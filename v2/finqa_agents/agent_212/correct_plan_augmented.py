import argparse
from typing import List

import tools_augmented as t

"""correct_plan_augmented.py (fixed)

This revised version handles the edge-case where certain countries do **not**
have site-statistics for every single year.  Instead of aborting when a missing
(year, country) pair is encountered, we simply treat the count as *zero* (i.e.,
we skip that country for the given year).

The business logic / multi-hop reasoning steps remain identical:
    1. Enumerate regions.
    2. For each region → enumerate country codes.
    3. For each country → retrieve its 2010 new-site count *if present*.
    4. Aggregate to obtain (domestic_total, worldwide_total).
    5. Compute the percentage with one-decimal precision.
"""


def compute_us_share(year: int = 2010) -> str:
    """Return the fraction of **all** new sites in *year* that are located in
    the "domestic" region (United States) formatted like "12.1%".
    """

    regions: List[str] = t.list_regions()

    worldwide_total = 0
    domestic_total = 0

    for region in regions:
        country_codes = t.get_countries_in_region(region)
        for cc in country_codes:
            # Some (year, country) pairs may legitimately be missing.  We treat
            # those as a zero-contribution rather than raising an exception.
            try:
                new_sites = t.get_new_sites_for_country(year, cc)
            except ValueError:
                # No stats for this country in the requested year → skip.
                continue

            worldwide_total += new_sites
            if region.lower() == "domestic":
                domestic_total += new_sites

    if worldwide_total == 0:
        raise RuntimeError(f"No site statistics available for year {year}.")

    percentage = (domestic_total / worldwide_total) * 100
    return f"{percentage:.1f}%"


def main(output_path: str):
    answer = compute_us_share(year=2010)
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute share of 2010 new sites located in the United States (domestic region)."
    )
    parser.add_argument("--output", required=True, help="Path to output file.")
    args = parser.parse_args()

    main(args.output)
