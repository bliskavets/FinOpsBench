import argparse
from pathlib import Path

from tools import (
    list_all_repurchase_period_labels,
    calculate_cash_outflow,
)

# ---------------------------------------------------------------------------
# correct_plan.py
# ---------------------------------------------------------------------------
# This script reproduces the calculation behind the disclosure figure
# "total cash outflow for stock repurchase in the last three months of 2018"
# by relying EXCLUSIVELY on the public tool interface found in tools.py.
# ---------------------------------------------------------------------------

def _compute_total_cash_outflow() -> float:
    """Return total cash spent (USD) across *all* available periods."""
    total = 0.0
    for period_label in list_all_repurchase_period_labels():
        total += calculate_cash_outflow(period_label)
    return total


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the total cash outflow for issuer share repurchases (in millions)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the final answer will be written.",
    )
    args = parser.parse_args()

    # Aggregate cash outflow and convert to millions of dollars.
    total_cash_usd = _compute_total_cash_outflow()
    total_cash_millions = total_cash_usd / 1_000_000

    # The company presents the figure rounded to one decimal place.
    answer_str = f"{total_cash_millions:.1f}"

    # Persist answer for the evaluation harness.
    output_path = Path(args.output).expanduser().resolve()
    output_path.write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
