import argparse
from tools import get_sale_proceeds_usd_mn, get_divestiture_gain_usd_mn

"""
correct_plan.py
================
This script shows—step-by-step—how an *ideal* agent could combine the
available high-level tools to answer the question:

    "what was the percentage gain on the sale of starter brand business?"

The percentage gain is interpreted as:

        gain recognised / original cost basis

where

        original cost basis = sale proceeds − gain recognised

All monetary figures are in millions of U.S. dollars, so the units cancel out
and no further scaling is necessary.  The final percentage is rounded to the
nearest whole number to match conventional reporting format (and the expected
answer "91%").

The solution purposely *only* employs the public tool functions exposed in
`tools.py`; it never touches the underlying SQLite database directly.  This
mirrors the constraints that will later be imposed on a language-model agent
interacting with the environment.
"""

def compute_percentage_gain_for_brand(brand: str) -> str:
    """Compute the percentage gain (rounded to whole %) for the given brand."""
    proceeds = get_sale_proceeds_usd_mn(brand)      # e.g. 60.0
    gain = get_divestiture_gain_usd_mn(brand)       # e.g. 28.6

    cost_basis = proceeds - gain                    # original cost basis
    if cost_basis == 0:
        raise ZeroDivisionError("Cost basis is zero; cannot compute percentage gain.")

    pct_gain = (gain / cost_basis) * 100            # percentage form
    pct_rounded = round(pct_gain)                   # nearest whole percent

    return f"{pct_rounded}%"                         # formatted as string


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage gain on Nike's sale of the Starter brand business."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_percentage_gain_for_brand("Starter")

    # Persist the answer so the test harness can validate it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
