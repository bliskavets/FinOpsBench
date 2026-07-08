import argparse
from tools_augmented import (
    get_total_debt_repurchase_cost,
    list_components_for_fiscal_year,
    get_component_amount,
)

"""correct_plan_augmented.py
================================
Deterministic reference implementation that solves the target
question using ONLY the public APIs exposed in *tools_augmented.py*.

The logic is intentionally written to touch more than one tool so that
any agent attempting to replicate the reasoning must perform a small
chain-of-thought / multi-hop deduction:

1. Discover what cost-components exist for fiscal-year 2005.
2. Identify the one that relates to "noncash interest rate swap losses".
3. Fetch the amount of that component as well as the aggregate total
   debt-repurchase cost figure.
4. Calculate the percentage share and format the answer exactly as
   expected (one decimal place followed by a percent sign).
"""

def solve_for_fiscal_year(fy: int) -> str:
    """Return formatted percentage answer for the given fiscal year."""
    # --- Hop #1: discover available components for FY ---
    available_components = list_components_for_fiscal_year(fy)

    # We look for the component that includes BOTH key substrings so that the
    # logic is robust to e.g. different capitalisation or additional words.
    target_substrings = [
        "interest rate swap losses",  # essential phrase
        "noncash",                    # qualifier present in the scenario
    ]

    # Find the first component name that contains all required substrings.
    matching_components = [
        comp for comp in available_components
        if all(sub in comp.lower() for sub in target_substrings)
    ]
    if not matching_components:
        raise RuntimeError(
            f"Could not locate the swap-loss component for FY{fy}. Components were: {available_components}"
        )

    # There should be exactly one such component.
    component_name = matching_components[0]

    # --- Hop #2: fetch numerical values ---
    total_mn = get_total_debt_repurchase_cost(fy)
    component_mn = get_component_amount(fy, component_name)

    # --- Hop #3: compute percentage ---
    pct = round((component_mn / total_mn) * 100, 1)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser(description="Compute correct answer using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer string.")
    args = parser.parse_args()

    answer = solve_for_fiscal_year(2005)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
