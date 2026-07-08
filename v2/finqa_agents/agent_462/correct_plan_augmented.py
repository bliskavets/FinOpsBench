import argparse
from pathlib import Path
from typing import List

# Import the *augmented* tool layer created in step-6
from tools_augmented import (
    list_expense_categories,
    get_expense_amount,
    percentage_change,
)


# ---------------------------------------------------------------------------
# Helper – gather per-year rental totals via primitive tools (multi-hop)
# ---------------------------------------------------------------------------

def compute_total_rental_expense(year: int) -> float:
    """Aggregate all rental-related expense categories for *year*.

    Rather than rely on the one-shot helper ``get_total_rental_expense`` we
    purposely exercise a *longer* reasoning chain so that the reference plan
    mirrors the multi-hop path the evaluation agent is expected to discover.
    """

    # 1) discover which categories are rental ones
    rental_categories: List[str] = list_expense_categories(rental_only=True)

    # 2) accumulate their individual amounts
    total: float = 0.0
    for cat in rental_categories:
        amt = get_expense_amount(year, cat)
        if amt is None:
            # Defensive – one would not expect missing data for rental cats
            raise RuntimeError(f"No expense figure for year={year} cat='{cat}'")
        total += amt

    return total


# ---------------------------------------------------------------------------
# Main entry-point (invoked by the evaluation harness)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Reference implementation that solves the rental-expense % change "
        "question using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # Step-1: obtain yearly totals *via* atomic tools (+ aggregation)
    # --------------------------------------------------------------
    total_2016 = compute_total_rental_expense(2016)
    total_2017 = compute_total_rental_expense(2017)

    # --------------------------------------------------------------
    # Step-2: percentage change utility (another hop)
    # --------------------------------------------------------------
    pct_change = percentage_change(total_2016, total_2017)

    # Round to nearest integer just like the disclosure in the scenario
    answer_str = f"{round(pct_change)}%"

    # --------------------------------------------------------------
    # Step-3: persist answer for automatic grading
    # --------------------------------------------------------------
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(answer_str)


if __name__ == "__main__":
    main()
