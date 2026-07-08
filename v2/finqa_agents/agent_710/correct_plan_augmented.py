import argparse
from pathlib import Path
import math

from tools_augmented import (
    get_gaap_nonoperating_income,
    list_nci_impacts,
    list_nonoperating_adjustments,
    sum_values,
    calculate_percentage,
)

"""
correct_plan_augmented.py
---------------------------------
Derive the answer to:

    "What is the non-operating income (expense) less net income (loss) attributable to NCI
     as adjusted as a percentage of non-operating income (expense) on a GAAP basis in 2013?"

The augmented database no longer stores the 2013 *as-adjusted* figure directly.  Instead we
have to reconstruct it from its building blocks:

  • GAAP non-operating income (table: gaap_nonoperating_income)
  • The set of individual NCI impacts     (table: nci_impacts)
  • The list of non-operating adjustments (table: nonoperating_adjustments)

Formula (derived from the original disclosure):

    adjusted_nonop = gaap_nonop            # starting point
                    – sum(nci_impacts)     # remove any income attributable to NCI
                    + sum(adjustments)     # apply management adjustments

Once the adjusted figure is reconstructed, divide it by the original GAAP number and round
**up** to two decimal places.
"""


def compute_adjusted_nonoperating_income(year: int) -> float:
    """Re-assemble *non-operating income (expense) less NCI, as adjusted* for `year`."""
    gaap_val = get_gaap_nonoperating_income(year)

    nci_total = sum_values(list_nci_impacts(year))          # positive => subtract from GAAP
    adj_total = sum_values(list_nonoperating_adjustments(year))

    # Apply the formula explained above
    adjusted = gaap_val - nci_total + adj_total
    return adjusted


def main():
    parser = argparse.ArgumentParser(
        description="Compute the requested BlackRock percentage for fiscal year 2013 (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    year = 2013

    # Step-1: Get denominator (GAAP non-operating income)
    gaap_val = get_gaap_nonoperating_income(year)

    # Step-2: Reconstruct numerator (as-adjusted value)
    adjusted_val = compute_adjusted_nonoperating_income(year)

    # Step-3: Convert to percentage (rounded **up** to 2 decimals)
    pct = calculate_percentage(adjusted_val, gaap_val, decimals=2)

    # Persist the answer
    Path(args.output).write_text(pct)


if __name__ == "__main__":
    main()
