import argparse
from typing import List

from tools_augmented import (
    list_all_categories,
    sum_cash_flow_category,
)

###############################################################################
# correct_plan_augmented.py
###############################################################################
# Ground-truth solution script for the *augmented* synthetic environment.
#
# Question to solve (unchanged):
#           "what was the net change in cash in 2016 in millions?"
#
# Data model in the augmented DB:
#   • cash_flow_details holds multiple component rows per (year, category).
#   • Irrelevant category "FX" as well as a miscellaneous payments table are
#     present to increase task complexity.
#
# Strategy implemented here (mirrors the reasoning path an optimal agent could
# follow):
#   1. Discover which high-level categories exist via list_all_categories().
#   2. Keep only the three canonical cash-flow sections (Operating, Investing,
#      Financing) and *ignore* everything else (e.g. "FX").
#   3. For each of those categories, aggregate all detailed rows of 2016 via
#      sum_cash_flow_category().
#   4. Sum the signed values → net change in cash.
#   5. Output the answer with one decimal place, stripping trailing zeros.
###############################################################################


CANONICAL_CATEGORIES = {"operating", "investing", "financing"}
TARGET_YEAR = 2016

def compute_net_change(year: int) -> float:
    categories: List[str] = list_all_categories()

    net_change: float = 0.0
    for cat in categories:
        if cat.lower() in CANONICAL_CATEGORIES:
            net_change += sum_cash_flow_category(year, cat)
    return net_change


def main(output_path: str):
    net = compute_net_change(TARGET_YEAR)
    answer = f"{net:.1f}".rstrip("0").rstrip(".")

    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file.")
    args = parser.parse_args()

    main(args.output)
