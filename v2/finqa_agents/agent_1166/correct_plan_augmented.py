import argparse
from pathlib import Path

# Import ONLY the high-level helper tools that the agent would have access to
from tools_augmented import (
    compute_cash_flow_delta,
    sum_working_capital_contribution,
)

# ---------------------------------------------------------------------------
# Deterministic "oracle" solution that follows the *augmented* reasoning path
# ---------------------------------------------------------------------------
# Target question
# ---------------
#   "What percent of the increase in net cash from operations between 2016 and
#    2017 was due to working-capital changes?"
#
# Multi-hop plan using the augmented tool set
# ------------------------------------------
# 1. Use `compute_cash_flow_delta` with activity="operating" to obtain the
#    total change (Δ) in operating cash between FY-2016 and FY-2017.
# 2. Obtain the aggregate working-capital contribution for FY-2017 with
#    `sum_working_capital_contribution`.  This function internally adds up the
#    individual driver rows (inventory, receivables, payables) and returns the
#    required 111.6 (millions).
# 3. Compute:  (working-capital contribution) / (total Δ)  × 100 → percentage.
# 4. Format the result to two decimal places followed by a percent sign.
# ---------------------------------------------------------------------------

def _compute_percentage(part: float, whole: float) -> float:
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when calculating percentage.")
    return (part / whole) * 100.0


def main() -> str:
    # Step-1: Δ operating cash from 2016 → 2017
    delta_operating_cash = compute_cash_flow_delta(2016, 2017, activity="operating")

    # Step-2: Working-capital aggregate for FY-2017
    wc_contribution_2017 = sum_working_capital_contribution(2017)

    # Step-3: Percentage of the increase attributable to WC changes
    pct = _compute_percentage(wc_contribution_2017, delta_operating_cash)

    # Round & format per expected answer style
    answer = f"{round(pct, 2):.2f}%"  # Two decimals, trailing percent sign
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Deterministic correct plan using augmented tool set to obtain the target answer."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer string should be written."
    )
    args = parser.parse_args()

    result = main()
    Path(args.output).write_text(result)
