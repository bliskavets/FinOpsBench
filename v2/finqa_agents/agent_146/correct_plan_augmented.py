"""correct_plan_augmented.py

Compute the percentage change in Tier 1 capital between 2012 and 2013 by
leveraging ONLY the abstractions exposed in *tools_augmented.py*.

Execution
---------
python correct_plan_augmented.py --output answer.txt

The script writes a single string such as ``"8%"`` to the file supplied via
``--output`` so that an evaluation harness can later compare it against the
agent’s answer.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from tools_augmented import (
    get_metric_id,
    fetch_capital_value,
    calculate_percentage_change,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Derive the percentage change in Tier 1 capital between 2012 and 2013 using augmented tools.",
    )
    parser.add_argument("--output", required=True, help="Path to file where the final answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Resolve the internal metric_id for the human-readable name.
    # ------------------------------------------------------------------
    tier1_metric_id = get_metric_id("tier_1_capital")

    # ------------------------------------------------------------------
    # 2️⃣  Retrieve raw numeric figures (in USD millions) for both years.
    # ------------------------------------------------------------------
    value_2012 = fetch_capital_value(tier1_metric_id, 2012)
    value_2013 = fetch_capital_value(tier1_metric_id, 2013)

    # ------------------------------------------------------------------
    # 3️⃣  Calculate the percentage change using helper logic.
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(value_2012, value_2013)

    # Round to the nearest whole percent to match the expected format.
    answer = f"{round(pct_change)}%"

    # ------------------------------------------------------------------
    # 4️⃣  Persist the result for downstream evaluation.
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
