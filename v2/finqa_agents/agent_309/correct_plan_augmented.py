import argparse
from typing import List

import tools_augmented as tools

"""correct_plan_augmented.py (patched)

The previous version of this script assumed that **every** division
returned by tools.list_divisions(active_only=True) had cash-flow data
for *all* fiscal years 2010-2012.  That assumption was invalid because
one of the active divisions ("International") has no data for those
core years – it only appears in the distractor years that are irrelevant
to the question.  Attempting to fetch its cash-flow therefore raised a
ValueError and crashed the script.

Fix
---
When building the consolidated cash-flow total for a year we now **skip**
any division that lacks data for that year.  This mirrors how a robust
agent would behave in the presence of incomplete data.

The high-level plan remains the same:
 1. Retrieve the list of *active* divisions.
 2. For each of the years 2010, 2011 and 2012, add up the cash-flow of
    those divisions **that actually report a figure** for the year.
 3. Compute the arithmetic mean of the three consolidated amounts.
 4. Output the answer as an integer string ("920").
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def consolidated_cash_flow(year: int, divisions: List[str]) -> float:
    """Return total cash flow (in millions) across the given *divisions*.

    Divisions that have **no** entry for the requested fiscal year are
    silently ignored.
    """
    total = 0.0
    for div in divisions:
        try:
            total += tools.get_cash_flow(year, div)
        except ValueError:
            # Division has no data for this year – skip it.
            continue
    return total


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Compute and write the average cash-flow 2010-2012."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output file path")
    args = parser.parse_args()

    # 1️⃣  Discover active divisions (may include ones w/o data for all years)
    active_divisions = tools.list_divisions(active_only=True)
    if not active_divisions:
        raise RuntimeError("No active divisions found in the database.")

    # 2️⃣  Consolidated cash-flow per year, skipping sparse divisions
    years_of_interest = [2010, 2011, 2012]
    consolidated_per_year = [consolidated_cash_flow(y, active_divisions) for y in years_of_interest]

    # 3️⃣  Average
    avg_cash_flow = tools.compute_average(consolidated_per_year)

    # 4️⃣  Format result exactly as expected
    answer_str = str(int(round(avg_cash_flow)))

    with open(args.output, "w") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()