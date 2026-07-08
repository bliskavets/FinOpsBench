import argparse
from pathlib import Path

from tools_augmented import (
    resolve_year_for_query,
    get_year_id,
    get_obligation_header_id,
    get_breakdown_components,
    sum_amounts,
)


# -----------------------------------------------------------------------------
# The *augmented* correct plan traverses the multi-table schema via dedicated
# helper-tools.  No direct SQL queries are executed here; everything funnels
# through the abstractions provided in `tools_augmented.py`.
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute total financing obligation using augmented tools.")
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be saved.")
    args = parser.parse_args()

    # 1) The question references year *2107* which is clearly a typo.  Rely on
    #    the resolver-tool to map it onto an existing calendar year.
    canonical_year: int = resolve_year_for_query(2107)

    # 2) Convert the calendar year into the internal surrogate key used by the
    #    database.
    year_id: int = get_year_id(canonical_year)

    # 3) Grab the header record corresponding to the *Financing Obligation* for
    #    that year.
    header_id: int = get_obligation_header_id(year_id, "Financing Obligation")

    # 4) Pull out only the short-term and long-term components; ignore any other
    #    entries that might reside in the breakdown.
    components = get_breakdown_components(
        header_id, desired_components=("short_term", "long_term"))

    # Safety check – if either component is missing, something is off.
    if set(components.keys()) != {"short_term", "long_term"}:
        raise RuntimeError("Expected short_term and long_term components not found.")

    # 5) Sum the two amounts (values are already in millions of USD) and round
    #    to two decimal places via the helper.
    total_financing_obligation: float = sum_amounts(list(components.values()))

    # 6) Persist the answer exactly as a string; downstream evaluation script
    #    will perform a string or float comparison.
    with Path(args.output).open("w") as fp:
        fp.write(str(total_financing_obligation))


if __name__ == "__main__":
    main()