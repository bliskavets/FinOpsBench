import argparse
from typing import List
import tools

"""
correct_plan.py

This script codifies the *reference reasoning chain* that leads to the
answer for

    "What is the total expected payments related to long-term debt,
     including capital leases in the next 24 months, in thousands?"

The reasoning steps (as they would have to be executed by any agent):

1. Ask the database which discrete calendar-year buckets the company
   discloses for its debt maturity schedule.  (tools.list_debt_maturity_years)
2. Sort the returned labels chronologically so that we know the order in
   which the cash flows occur.
3. Select the first *two* labels because 24 months == 2 years from the
   reference date (December 31, 2007).  Those labels are expected to be
   "2008" and "2009" but we rely on the data, not on hard-coding.
4. For each of the two labels, retrieve the corresponding cash amount
   (tools.get_debt_maturity_amount) and sum them.
5. Output the resulting integer as a string.
"""

# ---------------------------------------------------------------------------
# Helper logic
# ---------------------------------------------------------------------------

def pick_first_n_years(year_labels: List[str], n: int) -> List[str]:
    """Return the chronologically first *n* year labels from the list provided."""
    # The labels look like "2008", "2009", … – we can safely convert to int.
    ordered = sorted(year_labels, key=lambda y: int(y))
    return ordered[:n]


def compute_total_next_24_months() -> int:
    # Step 1 – obtain all explicit calendar-year maturity buckets
    years = tools.list_debt_maturity_years()
    if len(years) == 0:
        raise RuntimeError("No year buckets found in the debt maturity schedule.")

    # Step 2 – identify the two earliest years
    first_two_years = pick_first_n_years(years, 2)
    if len(first_two_years) < 2:
        raise RuntimeError("Debt maturity schedule contains fewer than two explicit years.")

    # Step 3 – fetch amounts and sum
    total = 0
    for y in first_two_years:
        total += tools.get_debt_maturity_amount(y)
    return total

# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main(output_path: str) -> None:
    answer = compute_total_next_24_months()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the correct answer for the debt-maturities question.")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()
    main(args.output)