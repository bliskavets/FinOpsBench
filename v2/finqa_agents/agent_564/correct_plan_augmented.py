import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Import the *augmented* tool-suite.  No direct SQL or data constants – the
# entire solution relies on the abstractions purposely exposed for an agent.
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_category,
    get_accrual_amount,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _discover_interest_penalties_category() -> str:
    """Return the *category_code* that represents the accrued I&P balance.

    The augmented DB contains **two** potentially confusing categories:
        1. "interest_and_penalties"              – *accrued* balance (needed)
        2. "interest_and_penalties_expense"      – current-period expense

    By searching for the keyword "accrued" we isolate the correct one,
    because only the first category's *label* contains that term.
    """
    matches = search_category("accrued")
    if not matches:
        raise RuntimeError("Expected to find at least one category containing 'accrued'.")

    # In this synthetic dataset the query is narrow enough to yield exactly
    # the target code, but we still defensively pick the first match.
    return matches[0]


# ---------------------------------------------------------------------------
# Main entry-point – compute the requested percentage increase
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser(
        description="Compute % increase in accrued balance for interest & penalties (2015→2016) using augmented tools"
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1️⃣  Identify the canonical category code for the accrued balance
    category_code = _discover_interest_penalties_category()

    # 2️⃣  Retrieve the two fiscal-year amounts (one DB hop per year)
    bal_2016 = get_accrual_amount(2016, category_code)
    bal_2015 = get_accrual_amount(2015, category_code)

    # 3️⃣  Calculate the *truncated* percentage increase, 2-decimal precision
    pct_inc = calculate_percentage_change(bal_2016, bal_2015, decimals=2)

    answer = f"{pct_inc}%"  # must include the percent sign exactly as expected

    # 4️⃣  Persist for evaluation harness
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
