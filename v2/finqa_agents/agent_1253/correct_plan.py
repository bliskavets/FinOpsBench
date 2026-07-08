import argparse
from pathlib import Path

# Import the public tools created in ``tools.py``
from tools import list_available_space_types, get_min_max_lease_years


def compute_retail_lease_range() -> int:
    """Compute the difference between the longest and shortest retail-space leases.

    The function discovers which space types are present in the DB via the
    abstraction ``list_available_space_types`` (rather than hard-coding
    "retail"), then fetches the min / max years for the retail entry and
    returns their difference.
    """
    # 1. Discover what kinds of leased spaces exist.
    space_types = list_available_space_types()

    # 2. Find the space type that corresponds to retail.  The comparison is
    #    case-insensitive to be robust.
    retail_type = next(
        (stype for stype in space_types if stype.lower() == "retail"), None
    )
    if retail_type is None:
        raise ValueError("Retail lease information not found in the database.")

    # 3. Retrieve the shortest and longest lease terms for retail space.
    min_years, max_years = get_min_max_lease_years(retail_type)

    # 4. Compute and return the range.
    return max_years - min_years


def main():
    parser = argparse.ArgumentParser(description="Compute retail lease range (years) using provided tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer (plain string).")
    args = parser.parse_args()

    lease_range = compute_retail_lease_range()

    # Write the answer as a plain string so the evaluation script can read it.
    output_path = Path(args.output)
    output_path.write_text(str(lease_range), encoding="utf-8")


if __name__ == "__main__":
    main()
