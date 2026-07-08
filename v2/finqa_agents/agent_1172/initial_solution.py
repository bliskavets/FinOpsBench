#!/usr/bin/env python3
"""
Initial solution for the synthetic environment.
The script reproduces, in a straightforward and fully transparent way, the
calculation that leads to the published correct answer (35.2%).  
It relies ONLY on the information contained in the narrative and the table that
were part of the scenario description.  Nothing is hard-coded except those
values – exactly as they appeared in the scenario – and the computational
procedure that converts them into the requested percentage.

Running example:
python initial_solution.py --output answer.txt
"""

import argparse
import json

# ---------------------------------------------------------------------------
# The two elements we need from the table for fiscal-year 2006 (May 28 2006)
#   • current portion of long-term debt = 2,131 (in millions)
#   • total debt                         = 6,049 (in millions)
# ---------------------------------------------------------------------------
TABLE_2006 = {
    "current_portion_long_term_debt": 2131,  # in millions, May 28 2006
    "total_debt": 6049                       # in millions, May 28 2006
}

def compute_percentage(current_portion: float, total_debt: float) -> float:
    """Return the percentage of *total_debt* represented by *current_portion*.

    The result is rounded to one decimal place as done in the published answer.
    """
    if total_debt == 0:
        raise ValueError("Total debt is zero – cannot compute percentage.")
    percentage = current_portion / total_debt * 100
    # round to one decimal place (e.g. 35.24… -> 35.2)
    return round(percentage, 1)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be stored")
    args = parser.parse_args()

    pct = compute_percentage(
        TABLE_2006["current_portion_long_term_debt"],
        TABLE_2006["total_debt"]
    )

    answer_str = f"{pct}%"

    # Persist the answer exactly as required (plain string)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()
