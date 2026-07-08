import argparse
from typing import List

# Import the *augmented* tool suite
from tools_augmented import (
    list_store_types,
    list_regions_for_store_type,
    get_store_count,
    get_total_store_count,
    calculate_percentage,
)


# ---------------------------------------------------------------------------
# Helper functions -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _choose_factory_store_type(store_types: List[str]) -> str:
    """Return the element from *store_types* that represents *factory* stores.

    The match is performed case-insensitively and tolerates additional wording
    a potential data engineer might have added (e.g. "factory_outlet").
    """
    for st in store_types:
        if "factory" in st.lower():
            return st
    raise ValueError("No store_type containing the token 'factory' found.")


def _identify_americas_region(regions: List[str]) -> str:
    """Return the region label that refers to the Americas (case-insensitive)."""
    for r in regions:
        if "americas" in r.lower():
            return r
    raise ValueError("No region whose name includes 'americas' was found.")


# ---------------------------------------------------------------------------
# Main computation -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the percentage of factory stores located in the Americas (augmented DB version)."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    snapshot_date = "2014-03-29"  # authoritative date from the scenario

    # Step 1 – discover the canonical *factory* store_type value
    store_types = list_store_types(snapshot_date)
    factory_type = _choose_factory_store_type(store_types)

    # Step 2 – enumerate regions that have counts for *factory* stores
    regions = list_regions_for_store_type(factory_type, snapshot_date)
    americas_region = _identify_americas_region(regions)

    # Step 3 – retrieve the numerical counts we need
    americas_count = get_store_count(americas_region, factory_type, snapshot_date)
    total_count = get_total_store_count(factory_type, snapshot_date)

    # Step 4 – calculate the percentage (rounded whole number)
    answer = calculate_percentage(americas_count, total_count)

    # Step 5 – persist answer for evaluation harness
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
