#!/usr/bin/env python3
"""
correct_plan_augmented.py

Leverages the *augmented* toolset (tools_augmented.py) to compute the answer to

    "What was the change in millions of total trade receivables net from 2015 to 2016?"

Multi-hop reasoning pathway implemented below mirrors the intended agent flow:
    1. Resolve the metric identifier from a *synonym* ("Trade Receivables Net").
    2. Retrieve the metric's 2016 value.
    3. Retrieve the metric's 2015 value.
    4. Calculate the delta (current – prior).

The result is written to the path supplied via the --output argument as a plain
string (no trailing newline).
"""
from __future__ import annotations

import argparse

# Import only the high-level abstractions an agent would have.
from tools_augmented import (
    find_metric_id,
    get_metric_value,
    compute_delta,
)

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute change in total trade receivables net using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Resolve metric_id via *synonym* rather than canonical name to
    #         emphasise the indirection introduced in the augmented schema.
    # ------------------------------------------------------------------
    metric_synonym = "Trade Receivables Net"  # one of the registered synonyms
    metric_id = find_metric_id(metric_synonym)

    # ------------------------------------------------------------------
    # Step 2 & 3: Fetch the fiscal-year values (in millions)
    # ------------------------------------------------------------------
    amount_2016 = get_metric_value(metric_id, 2016)
    amount_2015 = get_metric_value(metric_id, 2015)

    # ------------------------------------------------------------------
    # Step 4: Compute the change (current – prior)
    # ------------------------------------------------------------------
    change = compute_delta(amount_2016, amount_2015)

    # The question expects an integer answer in millions.
    answer_str = f"{int(change)}"  # Expected output: "-92"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)

if __name__ == "__main__":
    main()
