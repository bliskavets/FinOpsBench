import argparse

# Import the higher-level helper functions that wrap SQL access.
from tools_augmented import (
    get_rent_obligation,
    get_sublease_income,
    calc_percentage,
)

"""correct_plan_augmented.py

This script contains a *deterministic* (non-agent) reference solution that
leverages the abstractions exposed in ``tools_augmented.py`` to compute the
answer to the question:

    «What portion of the rent obligations will be paid-off through sublease
     rental income for 2008?»

The augmented database splits lease data by *asset type* (office vs equipment),
so to replicate the figure that appears in the footnote we must:

1. Aggregate the rent obligations for **all** asset types in the 2008 period.
2. Aggregate the sub-lease rental income for **all** asset types in 2008.
3. Express (2) as a percentage of (1), rounded to one decimal place.

The helper functions already perform the aggregation when the *asset_type*
argument is omitted, thus the required multi-hop reasoning is captured even
though the code looks succinct.
"""


def main(output_path: str) -> None:
    # Step 1 & 2 — obtain totals for the 2008 fiscal period
    period_label = "2008"
    total_obligation = get_rent_obligation(period_label)  # SUM across asset types
    total_sublease  = get_sublease_income(period_label)   # SUM across asset types

    # Step 3 — compute percentage string (e.g. "12.6%")
    answer = calc_percentage(total_sublease, total_obligation, decimals=1)

    # Persist the reference answer for the evaluator
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    main(args.output)
