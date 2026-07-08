import argparse
from tools_augmented import (
    resolve_asset_category,
    list_fiscal_years,
    get_securitization_amount,
    add_numbers,
)

"""
correct_plan_augmented.py
=========================
This script contains an *oracle* implementation of the multi-hop reasoning
required to answer the target question using ONLY the public interface exposed
by *tools_augmented.py*.

Question recap (from the system prompt that will be supplied to the agent):
    "In millions for 2013, 2012 and 2011, what was total commercial mortgages?"

Background discussion (why 2011 is **not** included in the total):
In the underlying annual-report table the numeric cell that appears under the
2011 column for "commercial mortgages" (value `2014`) is, in reality, the first
cell for the **next** row ("other financial assets").  Therefore the recognised
figures for commercial mortgages are only for fiscal-years 2013 and 2012.  The
published total is accordingly 6,086 + 300 = 6,386 (all numbers already in
millions so no scaling required).

The augmented database purposefully *omits* a 2011 record for commercial
mortgages – this forces an agent (and us in this oracle implementation) to:  
1. Discover the available fiscal years via a dedicated tool.  
2. Decide which years belong to the total.  
3. Fetch each amount individually.  
4. Add them together with a calculator utility.

We follow exactly that strategy below.
"""

# The fiscal years that constitute the authentic total
TARGET_YEARS = {2013, 2012}


def compute_total_commercial_mortgages() -> int:
    """Return the total (in millions) of commercial mortgages for 2013 & 2012."""

    # 1. Resolve any alias to the canonical asset category name (defensive step).
    canonical_name = resolve_asset_category("commercial mortgages")  # "Commercial Mortgages"

    # 2. Enumerate all fiscal years that exist for this category.
    available_years = list_fiscal_years(canonical_name)

    # 3. Keep only the years that matter for the published total.
    years_we_need = [y for y in available_years if y in TARGET_YEARS]

    # Sanity-check that both years are present in the DB.
    if len(years_we_need) != len(TARGET_YEARS):
        missing = TARGET_YEARS.difference(years_we_need)
        raise ValueError(f"Database missing expected fiscal years: {sorted(missing)}")

    # 4. Retrieve each amount individually using the dedicated tool.
    amounts = [get_securitization_amount(canonical_name, yr) for yr in years_we_need]

    # 5. Aggregate using the calculator utility.
    total_mn = add_numbers(amounts)
    return int(total_mn)


def main():
    parser = argparse.ArgumentParser(description="Compute the gold answer and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    answer_val = compute_total_commercial_mortgages()

    with open(args.output, "w") as fh:
        fh.write(str(answer_val))


if __name__ == "__main__":
    main()
