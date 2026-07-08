#!/usr/bin/env python3
"""
correct_plan_augmented.py

Deterministic reference solution that leverages the *augmented* tool-set to
answer the task:

    "What is the total value of non-vested shares as of May 31, 2009 (in
    millions)?"

Reasoning chain (mirrors what an agent must discover):

1. Identify the batch_code(s) that correspond to
      • award_type  =  "non-vested"
      • iso_date    =  "2009-05-31"
   – There should be exactly one such batch ("NV_20090531").
2. Fetch the number of share awards (in thousands) for that batch.
3. Convert the figure from thousands → absolute share count.
4. Obtain the weighted-average grant-date fair value *as of* 2009-05-31.
5. Multiply shares × price_per_share to get total dollars.
6. Convert dollars → millions (rounded to one decimal place per toolbox rule).
7. Persist answer to --output as a plain string (e.g., "32.0").

No scenario text or table is consulted directly – we solely rely on
`tools_augmented.py`, exactly as an LLM agent would have to.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from tools_augmented import (
    find_batch_codes_by_type_and_date,
    get_share_awards_thousands,
    convert_thousands_to_shares,
    get_fair_value_as_of,
    multiply,
    dollars_to_millions,
)

# ---------------------------------------------------------------------------
# Core deterministic computation
# ---------------------------------------------------------------------------

def compute_total_value_millions() -> float:
    """Carry out the 6-step plan outlined in the module docstring."""
    award_type_label = "non-vested"
    iso_date = "2009-05-31"

    # Step 1 – locate the relevant batch code
    batch_codes = find_batch_codes_by_type_and_date(award_type_label, iso_date)
    if not batch_codes:
        raise RuntimeError("No batch code found for non-vested shares on 2009-05-31.")
    if len(batch_codes) > 1:
        # The data generator is designed such that this should not happen, but be safe.
        raise RuntimeError(f"Ambiguous result – multiple batch codes found: {batch_codes}")
    batch_code = batch_codes[0]

    # Step 2 – raw figure in thousands
    share_awards_thousands = get_share_awards_thousands(batch_code)

    # Step 3 – convert to absolute number of shares
    total_shares = convert_thousands_to_shares(share_awards_thousands)

    # Step 4 – fair value per share (USD)
    fair_value = get_fair_value_as_of(batch_code, iso_date)

    # Step 5 – total dollar amount
    total_dollars = multiply(total_shares, fair_value)

    # Step 6 – express in millions (one decimal place)
    return dollars_to_millions(total_dollars)


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Compute total value of non-vested shares as of 2009-05-31 (in millions).",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer will be written.",
    )
    args = parser.parse_args(argv)

    answer = compute_total_value_millions()

    # Persist the answer as plain text
    Path(args.output).write_text(f"{answer}")


if __name__ == "__main__":
    main()
