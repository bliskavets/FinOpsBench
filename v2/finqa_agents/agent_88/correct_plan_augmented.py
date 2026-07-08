import argparse
from typing import Set

from tools_augmented import (
    list_authorities_with_open_cases,
    get_open_cases_for_authority,
    get_current_year_ranges_for_case,
    expand_year_range,
)


def collect_current_controversy_years() -> Set[int]:
    """Return a set of **distinct** tax years that are *currently* under
    controversy, by composing the augmented tool-kit step-by-step.
    """
    years: Set[int] = set()

    # 1️⃣  Which authorities have at least one *open* controversy case?
    for authority in list_authorities_with_open_cases():
        # 2️⃣  For every such authority obtain all of its OPEN cases (IDs).
        for case_id, _title in get_open_cases_for_authority(authority):
            # 3️⃣  For every open case, fetch all *current* year-ranges.
            for start_year, end_year in get_current_year_ranges_for_case(case_id):
                # 4️⃣  Expand each inclusive range into individual years.
                years.update(expand_year_range(start_year, end_year))

    return years


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Execute the multi-hop reasoning chain with the provided tools.
    distinct_years = collect_current_controversy_years()
    answer = str(len(distinct_years))  # The question expects a *count*.

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
