#!/usr/bin/env python3
"""
correct_plan_augmented.py

Deterministic solution that navigates the AUGMENTED synthetic database – via
`tools_augmented.py` – to reproduce the disclosed answer (10).

Algorithmic path (multi-hop, all through public tools):
1. Translate the narrative expression “first quarter 2012” → ISO date using
   `get_quarter_end_date` → 2012-03-31.
2. Fetch the TOTAL unresolved-balance figure for vintage-2007 loans at that
   date with `get_total_balance_millions` → 100 million.
3. Determine the immediately preceding quarter-end via
   `get_previous_quarter_end_date` (this hides the calendar logic & DB join)
   → 2011-12-31.
4. Retrieve the total balance for the same vintage at that earlier cut-off
   with another `get_total_balance_millions` call → 90 million.
5. Compute the change (100 − 90) = 10 million and write it as plain text to
   the file specified by `--output`.

The chain therefore exercises three distinct helper tools and two database
round-trips – enough complexity to force a reasoning agent to plan multiple
steps yet still deterministic.
"""
from __future__ import annotations

import argparse
from pathlib import Path

# Domain-level helper tools ----------------------------------------------------
from tools_augmented import (
    get_quarter_end_date,
    get_previous_quarter_end_date,
    get_total_balance_millions,
)


def main(output_fp: str | Path) -> None:
    vintage = 2007  # The origination year we are analysing

    # Step 1 – ISO date for first quarter 2012
    q1_2012_iso = get_quarter_end_date(2012, 1)  # '2012-03-31'

    # Step 2 – Total balance for that quarter
    q1_balance_mn = get_total_balance_millions(vintage, q1_2012_iso)

    # Step 3 – Locate the immediately PREVIOUS quarter end according to DB
    prev_q_iso = get_previous_quarter_end_date(q1_2012_iso)  # '2011-12-31'

    # Step 4 – Fetch its balance as well
    prev_balance_mn = get_total_balance_millions(vintage, prev_q_iso)

    # Step 5 – Calculate the change (first vs. second quarter comparison in the filing’s wording)
    change_mn = q1_balance_mn - prev_balance_mn

    # Persist the answer ------------------------------------------------------
    with open(output_fp, "w", encoding="utf-8") as f:
        f.write(str(change_mn))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the correct answer for the augmented synthetic environment task."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    main(Path(args.output))
