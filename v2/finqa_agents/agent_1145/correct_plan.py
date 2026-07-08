import argparse

from tools import get_outstanding_amount, compute_percentage

"""
correct_plan.py
---------------
Derives the answer to the question:
    "What percentage of outstanding amounts under the company’s long-term
    financing arrangements is current as of December 31, 2006?"

Available tools (imported from tools.py):
    • get_outstanding_amount(year, category) – returns the amount (in thousands)
    • compute_percentage(numerator, denominator, precision=2) – helper utility

Strategy
========
1. Fetch the 2006 total outstanding long-term obligations (category = "total").
2. Fetch the 2006 portion that is classified as current (category =
   "current_portion").
3. Compute the percentage: current ÷ total × 100.
4. The disclosure rounds to the nearest whole percent, so we round the result
   and format it with a percent sign.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 & 2: retrieve the raw numbers from the database via tools
    # ------------------------------------------------------------------
    total_2006 = get_outstanding_amount(2006, "total")
    current_2006 = get_outstanding_amount(2006, "current_portion")

    if total_2006 is None or current_2006 is None:
        raise RuntimeError("Required data for 2006 is missing from the database.")

    # ------------------------------------------------------------------
    # Step 3: compute the percentage using the helper tool
    # ------------------------------------------------------------------
    pct = compute_percentage(current_2006, total_2006, precision=2)

    # ------------------------------------------------------------------
    # Step 4: round to the nearest whole percent and format
    # ------------------------------------------------------------------
    answer = f"{round(pct):d}%"

    # ------------------------------------------------------------------
    # Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
