import argparse
from typing import List

# Import *only* the public tools from the augmented tool layer
after_tools_import = False
try:
    from tools_augmented import (
        list_divisions,
        get_quarterly_sales,
        sum_quarterly_sales,
        compute_average,
    )
    after_tools_import = True
except Exception as e:
    # When this script is executed in isolation (unit-tests while the full
    # repo is not yet assembled) the tools_augmented module may be missing.
    # In that case we re-raise so the failure is visible.
    raise


# ---------------------------------------------------------------------------
# correct_plan_augmented.py
# ---------------------------------------------------------------------------
# Expert reference implementation that solves the task *via* the more complex
# tool-chain exposed in tools_augmented.py (multi-hop).  The algorithmic steps
# are:
#   1. Validate that the "MST" division exists using list_divisions().
#   2. For each target year (2013-2015):
#        2.a Retrieve the four quarterly net-sales figures with
#             get_quarterly_sales("MST", year).
#        2.b Collapse them into the full-year total through
#             sum_quarterly_sales().
#   3. Use compute_average() over the three annual totals.
#   4. Round to the nearest integer and write to --output.
# ---------------------------------------------------------------------------

def _yearly_net_sales_via_quarters(years: List[int]) -> List[int]:
    """Helper that maps each *year* to its summed quarterly net-sales."""
    totals = []
    for yr in years:
        quarters = get_quarterly_sales("MST", yr)
        total = sum_quarterly_sales(quarters)
        totals.append(total)
    return totals


def main():
    parser = argparse.ArgumentParser(
        description="Compute average MST net sales (2013-2015) using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # 1. Ensure MST division is present (defensive programming)
    if "MST" not in list_divisions():
        raise RuntimeError("Division 'MST' not found in augmented database.")

    # 2. Gather full-year net-sales totals via the quarterly path
    target_years = [2013, 2014, 2015]
    annual_totals = _yearly_net_sales_via_quarters(target_years)

    # 3. Arithmetic mean
    avg_sales = compute_average(annual_totals)
    avg_sales_int = int(round(avg_sales))

    # 4. Persist answer
    with open(args.output, "w") as f:
        f.write(str(avg_sales_int))


if __name__ == "__main__":
    main()
