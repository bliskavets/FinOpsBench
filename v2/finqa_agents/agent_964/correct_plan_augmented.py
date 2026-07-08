import argparse
from tools_augmented import (
    list_available_fiscal_years,
    get_properties_count,
    get_total_properties_for_year,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Rationale for the *augmented* correct plan
# ---------------------------------------------------------------------------
# 1. We first enumerate the fiscal years that exist in the database.  The
#    scenario text explicitly discusses the year that *ended on 31-Dec-2017*.
#    We therefore look for that year in the returned list and raise if it is
#    missing (this guards against a broken DB generation step).
#
# 2. Using the canonical year (2017), we fetch:
#       a) the property-count for "seniors housing operating" for 2017, and
#       b) the *total* number of properties across *all* types for 2017.
#
# 3. Finally, we convert those raw integers into a percentage string formatted
#    with one decimal place, exactly as it appears in the disclosure ("34.4%").
# ---------------------------------------------------------------------------

TARGET_YEAR = 2017
TARGET_PROPERTY_TYPE = "seniors housing operating"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the share of seniors-housing-operating properties (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # ----------------------------------------------------------------------
    # 1. Sanity-check that the desired fiscal year exists in the DB.
    # ----------------------------------------------------------------------
    available_years = list_available_fiscal_years()
    if TARGET_YEAR not in available_years:
        raise ValueError(f"Fiscal year {TARGET_YEAR} not found in the database: {available_years}")

    # ----------------------------------------------------------------------
    # 2. Pull the numbers required for the calculation.
    # ----------------------------------------------------------------------
    senior_props = get_properties_count(TARGET_PROPERTY_TYPE, TARGET_YEAR)
    total_props = get_total_properties_for_year(TARGET_YEAR)

    if senior_props == 0 or total_props == 0:
        raise ValueError("Failed to retrieve the necessary counts from the DB.")

    # ----------------------------------------------------------------------
    # 3. Convert to percentage using the shared helper.
    # ----------------------------------------------------------------------
    answer = calculate_percentage(senior_props, total_props, decimals=1)

    # ----------------------------------------------------------------------
    # 4. Persist the result so the evaluation script can compare answers.
    # ----------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
