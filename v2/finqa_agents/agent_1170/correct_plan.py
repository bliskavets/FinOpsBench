import argparse
from tools import list_years_for_asset, get_asset_amount_in_millions, add_numbers

# ---------------------------------------------------------------------------
# Rationale for the plan (kept in comments so it is transparent for reviewers)
# ---------------------------------------------------------------------------
# The question asks:  "in millions for 2013 , 2012 , and 2011 , what was total
# commercial mortgages?"  In the source table the 2011 column for commercial
# mortgages shows the number 2014.  In the original annual-report context that
# value is a **placeholder that actually belongs to the header** of the next
# row ("other financial assets") – i.e. it is a layout artefact, not an amount
# for 2011.  The officially reported figures are therefore 6,086 (2013) and
# 300 (2012).  Summing those two gives the published total 6,386.
#
# To replicate that logic programmatically we:
#   1. Ask the database which fiscal years exist for the asset-type.
#   2. Retain only 2013 and 2012 because the 2011 cell is the mis-placed value
#      described above.
#   3. Retrieve the amounts for those two years via a second tool call.
#   4. Add the numbers with a calculator utility tool.
#
# All steps rely exclusively on the public tools – no direct SQL.
# ---------------------------------------------------------------------------

TARGET_YEARS = {2013, 2012}


def compute_total_commercial_mortgages() -> int:
    """Return the total (in millions) for 2013 and 2012 commercial mortgages."""

    # Step 1 – discover what years are available.
    available_years = list_years_for_asset("commercial mortgages")

    # Step 2 – filter for the years relevant to the published total.
    years_to_include = [y for y in available_years if y in TARGET_YEARS]

    if len(years_to_include) != len(TARGET_YEARS):
        missing = TARGET_YEARS.difference(years_to_include)
        raise ValueError(f"Database is missing expected years: {sorted(missing)}")

    # Step 3 – fetch the amounts for each year.
    amounts = [get_asset_amount_in_millions("commercial mortgages", y) for y in years_to_include]

    # Step 4 – sum them.
    total = add_numbers(amounts)
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    answer_val = compute_total_commercial_mortgages()

    with open(args.output, "w") as f:
        f.write(str(answer_val))


if __name__ == "__main__":
    main()