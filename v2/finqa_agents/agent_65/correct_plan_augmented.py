import argparse

from tools_augmented import (
    get_business_unit_id,
    get_firm_metric,
    get_annual_metric,
    calculate_percentage,
)


# ---------------------
# Core computation logic
# ---------------------

def compute_cib_share(year: int = 2016) -> str:
    """Compute what percentage the CIB Markets BU net interest income represents
    of the *firm-wide* net interest income on a managed basis for the supplied
    year (default: 2016).

    The calculation path intentionally follows multiple hops:
      1. Resolve the business-unit identifier for "CIB Markets".
      2. Pull the BU-specific Net Interest Income for that year.
      3. Pull the consolidated Net Interest Income (managed basis) for that year.
      4. Express (2) as a percentage of (3) rounded to one decimal place.
    """

    # Step-1: map human-readable BU name to its internal id used in the DB
    cib_bu_id = get_business_unit_id("CIB Markets")

    # Step-2: obtain the BU-level net interest income
    cib_nii = get_annual_metric(year, cib_bu_id, "net_interest_income")

    # Step-3: obtain the firm-wide (consolidated) net interest income – managed basis
    total_nii_managed = get_firm_metric(year, "net_interest_income_managed")

    # Step-4: percentage conversion (one decimal place per reporting convention)
    return calculate_percentage(cib_nii, total_nii_managed, decimals=1)


# ---------------------
# CLI entry-point
# ---------------------

def main():
    parser = argparse.ArgumentParser(description="Compute answer for JPM CIB NII share question using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_cib_share()

    # persist answer exactly as expected (e.g. "13.4%")
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
