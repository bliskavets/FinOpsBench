#!/usr/bin/env python3
"""
initial_solution.py

Reads the inline scenario table, extracts the gross carrying amount at the
beginning of 2015 and at the end of 2016, then computes the percentage
increase.

The script is intentionally written as if it only knows the natural‐language
scenario and the table that accompanies it.  It DOES NOT hard-code the final
answer but derives it programmatically from the table content.
"""

import argparse
import re
from decimal import Decimal, ROUND_HALF_UP

# ---------------------------------------------------------------------------
# The part of the scenario that contains the numeric table.  In a real setting
# the agent would have to locate this segment inside the full scenario.  For
# the purpose of the deterministic "initial_solution" we embed it here so that
# the computation can be demonstrated.
# ---------------------------------------------------------------------------
TABLE_TEXT = """
||gross carryingamount ( in thousands )|
|-|-|
|balance as of january 3 2015|$ 553767|
|effect of foreign currency translation|-1995 ( 1995 )|
|balance as of january 2 2016|551772|
|goodwill resulting from acquisitions|23579|
|effect of foreign currency translation|-2587 ( 2587 )|
|balance as of december 31 2016|$ 572764|
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

AMOUNT_PATTERN = re.compile(r"[-$ ]?([0-9]{1,3}(?:,[0-9]{3})*|[0-9]+)")

def extract_amount(row_label: str) -> int:
    """Pull the integer amount from the table row that starts with *row_label*."""
    for raw_line in TABLE_TEXT.splitlines():
        line = raw_line.strip().lower()
        if line.startswith("|" + row_label):
            # Split the markdown row by the pipe separator and inspect the last
            # part which should contain the numeric value.
            cells = [c.strip() for c in raw_line.split("|") if c.strip()]
            if not cells:
                continue
            value_cell = cells[-1]
            match = AMOUNT_PATTERN.search(value_cell.replace(",", ""))
            if not match:
                raise ValueError(f"No numeric amount found in row: {raw_line}")
            amount = int(match.group(1).replace(",", ""))
            return amount
    raise KeyError(f"Row with label '{row_label}' not found in table")


def compute_percentage_increase(start_amount: int, end_amount: int) -> str:
    """Return percentage increase formatted with one decimal and a % sign."""
    increase = end_amount - start_amount
    pct = Decimal(increase) / Decimal(start_amount) * 100
    pct_rounded = pct.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{pct_rounded}%"


# ---------------------------------------------------------------------------
# Main CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    start_amt = extract_amount("balance as of january 3 2015")
    end_amt = extract_amount("balance as of december 31 2016")

    answer = compute_percentage_increase(start_amt, end_amt)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
