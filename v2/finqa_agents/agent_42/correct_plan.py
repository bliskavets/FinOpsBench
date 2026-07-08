import argparse

from tools import (
    get_vie_revenue_for_year,
    get_total_revenue_for_year,
    compute_percentage,
)

"""correct_plan.py

Derives the answer to the question:
    "in 2003 what was the percent of the total revenues from vies?"

Strategy (to be mimicked later by an agent):
    1. Look up the numeric amount of revenue originating from VIEs for 2003
       using the dedicated database-access tool.
    2. Look up JPMorgan Chase’s total revenue for the same year.
    3. Calculate the share of VIE revenue in percent, rounded to one decimal
       place, using the helper tool that enforces deterministic formatting.
    4. Persist the result to the file supplied via --output so that the
       evaluation harness can read it.
"""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute JPMorgan Chase VIE revenue share for 2003."
    )
    parser.add_argument(
        "--output", required=True, help="Path of the file that will receive the answer"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Gather atomic facts via tools
    # ------------------------------------------------------------------
    year = 2003
    vie_revenue = get_vie_revenue_for_year(year)      # in millions USD
    total_revenue = get_total_revenue_for_year(year)  # in millions USD

    # ------------------------------------------------------------------
    # 2️⃣  Compute the desired percentage in a consistent format
    # ------------------------------------------------------------------
    answer = compute_percentage(vie_revenue, total_revenue, decimals=1)

    # ------------------------------------------------------------------
    # 3️⃣  Emit the final answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
