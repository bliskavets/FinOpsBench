#!/usr/bin/env python3
"""
correct_plan.py

Uses the abstractions defined in tools.py to compute the answer to:
    "what was the change in millions of total trade receivables net from 2015 to 2016?"

The script intentionally follows the same multi-hop reasoning path an agent is
expected to discover:
    1. Fetch 2016 total-trade-receivables-net amount.
    2. Fetch 2015 total-trade-receivables-net amount.
    3. Calculate the difference (current – prior).

The result is written to the location provided via the --output argument as a
plain string (no newline added).
"""
from __future__ import annotations

import argparse

# Import the high-level tools (abstractions) available to the agent
from tools import (
    get_trade_receivables_net_amount,
    calculate_change,
)

def main() -> None:
    parser = argparse.ArgumentParser(description="Compute the requested receivables change using provided tools")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step 1 & 2: obtain individual year amounts
    # ---------------------------------------------------------------------
    amount_2016 = get_trade_receivables_net_amount(2016)
    amount_2015 = get_trade_receivables_net_amount(2015)

    # ---------------------------------------------------------------------
    # Step 3: compute the change (current – prior)
    # ---------------------------------------------------------------------
    change = calculate_change(amount_2016, amount_2015)

    # The table amounts are already expressed in millions; format as integer
    answer_str = f"{int(change)}"  # expected "-92"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)

if __name__ == "__main__":
    main()
