import argparse
from pathlib import Path

# Import augmented tool layer
from tools_augmented import (
    list_space_types,
    get_policy_codes_by_space,
    get_min_max_lease_years_for_policy,
)


def compute_retail_lease_range_augmented() -> int:
    """Follow a multi-hop path through the augmented tool API to derive
    the range (max – min) of retail lease lengths, in years.

    Hop 1  – Discover which space types exist            → list_space_types()
    Hop 2  – Select the policy code(s) linked to "retail"→ get_policy_codes_by_space()
    Hop 3  – Retrieve min/max term for that policy       → get_min_max_lease_years_for_policy()
    Hop 4  – Compute the numeric range
    """

    # Hop 1: introspect available space categories
    all_spaces = list_space_types()

    # Guard: ensure "retail" exists (case-insensitive)
    retail_name = next((s for s in all_spaces if s.lower() == "retail"), None)
    if retail_name is None:
        raise RuntimeError("Retail space type not found in the database.")

    # Hop 2: resolve lease-policy code(s) associated with retail space
    policy_codes = get_policy_codes_by_space(retail_name)
    if not policy_codes:
        raise RuntimeError("No lease policy associated with retail space.")

    # It is theoretically possible that multiple policies apply to retail
    # space. To stay generic we compute the global min of mins and max of
    # maxes, then derive the overall range.
    mins, maxs = [], []
    for code in policy_codes:
        min_years, max_years = get_min_max_lease_years_for_policy(code)
        mins.append(min_years)
        maxs.append(max_years)

    overall_range = max(maxs) - min(mins)
    return overall_range


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute range of retail lease terms using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer (plain string).")
    args = parser.parse_args()

    result = compute_retail_lease_range_augmented()

    Path(args.output).write_text(str(result), encoding="utf-8")


if __name__ == "__main__":
    main()