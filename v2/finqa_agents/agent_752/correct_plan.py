import argparse
from typing import List

from tools import list_cash_flow_categories, get_cash_flow_amount

# -----------------------------------------------------------------------------
# correct_plan.py (step 4)
# -----------------------------------------------------------------------------
# This script represents the *ground-truth* reasoning chain an agent is expected
# to discover.  It solves the question:
#     "what was the net change in cash in 2016 in millions?"
# by taking the following steps:
#   1. Ask the DB (through the tooling layer) which cash-flow categories exist.
#   2. For the target year (2016) obtain the amount for every category.
#   3. Aggregate those signed amounts – the result is the net change in cash.
#   4. Emit the answer as a concise string (e.g. "35.4").
# -----------------------------------------------------------------------------

def compute_net_cash_change(year: int) -> float:
    """Return the net change in cash for *year* (in millions of USD)."""
    categories: List[str] = list_cash_flow_categories()
    return sum(get_cash_flow_amount(year, cat) for cat in categories)


def main(output_path: str):
    target_year = 2016
    net_change = compute_net_cash_change(target_year)

    # Keep a single decimal place to match the source data’s precision.
    answer = f"{net_change:.1f}".rstrip("0").rstrip(".")

    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file.")
    args = parser.parse_args()

    main(args.output)