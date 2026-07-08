#!/usr/bin/env python
"""
correct_plan.py

Step 4:  Ground-truth solution that uses ONLY the public tools defined in
`tools.py` to obtain the final numeric answer for the question:

    "what is the total value of restricted stock units outstanding at
     October 30 , 2010?"

The approach mirrors how a capable agent should reason:

1. Ask the tool layer for the number of RSUs outstanding on 2010-10-30.
2. Ask for the weighted-average grant-date fair value per share on the same date.
3. Multiply the two values.
4. Round to one decimal place (half-away-from-zero) because the reference
   answer in the original scenario is presented to one decimal place.

The script writes the answer (as a **plain string**, e.g. "35685.7") to the
path passed via `--output`.
"""
from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP

# Import the public tool layer
from tools import get_units_outstanding, get_rsu_grant_fair_value


def compute_total_rsu_value(date_iso: str) -> str:
    """Return the total RSU value (rounded to 1 decimal) as a string."""
    units = get_units_outstanding(date_iso)
    fair_val = get_rsu_grant_fair_value(date_iso)

    # Use Decimal for precise rounding (bankers-style half-up)
    total = (Decimal(units) * Decimal(str(fair_val))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return str(total)


def main():
    parser = argparse.ArgumentParser(description="Compute total value of RSUs outstanding on 2010-10-30 using provided tools")
    parser.add_argument("--output", required=True, help="File path to write the final answer string")
    args = parser.parse_args()

    answer = compute_total_rsu_value("2010-10-30")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
