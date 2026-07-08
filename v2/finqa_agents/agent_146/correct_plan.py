"""correct_plan.py

Use the high-level tools defined in tools.py to reproduce the correct
answer to the question:
    "What was the percentage change in Tier 1 capital between 2012 and 2013?"

The script must be runnable as:
    python correct_plan.py --output answer.txt
and will write a single string such as "8%" to the supplied file.
"""

from __future__ import annotations

import argparse
from pathlib import Path

# Import the abstractions ("tools") the agent will also have access to.
from tools import get_capital_value, calculate_percentage_change


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute percentage change in Tier 1 capital from 2012 to 2013 via tools."  # noqa: E501
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Retrieve the relevant numeric facts using the database abstraction.
    # ---------------------------------------------------------------------
    tier1_2012 = get_capital_value("tier_1_capital", 2012)  # value in millions USD
    tier1_2013 = get_capital_value("tier_1_capital", 2013)

    # ---------------------------------------------------------------------
    # 2️⃣  Derive the required figure (percentage change) using another tool.
    # ---------------------------------------------------------------------
    pct_change = calculate_percentage_change(tier1_2012, tier1_2013)

    # ---------------------------------------------------------------------
    # 3️⃣  Format the answer exactly as expected (nearest whole percent).
    # ---------------------------------------------------------------------
    answer_str = f"{round(pct_change)}%"

    # Persist the result so the evaluation harness can read it.
    Path(args.output).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
