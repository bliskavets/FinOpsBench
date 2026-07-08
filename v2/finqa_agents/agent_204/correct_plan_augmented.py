import argparse
from pathlib import Path

# Import *only* the high-level abstractions exposed to the agent.
from tools_augmented import (
    list_fiscal_years,
    get_repurchase_reserve_balance,
    compute_difference,
)


###############################################################################
# correct_plan_augmented.py                                                    #
# --------------------------------------------------------------------------- #
# Programmatic "ground-truth" solution built on top of the *augmented* tool   #
# layer.  The logic purposefully performs multiple hops even though the final #
# calculation is straightforward.                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the net change in Citigroup's repurchase reserve "
        "between 2008 and 2009 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discovery: confirm the database actually contains the years we
    #    intend to analyse.  This mirrors the type of defensive coding an
    #    intelligent agent should perform when confronted with an unknown
    #    environment.
    # ------------------------------------------------------------------
    available_years = set(list_fiscal_years())
    required_years = {2008, 2009}
    if not required_years.issubset(available_years):
        missing = required_years - available_years
        raise RuntimeError(f"Missing fiscal-year data for: {sorted(missing)}")

    # ------------------------------------------------------------------
    # 2. Retrieve the individual year-end balances via the abstraction.
    # ------------------------------------------------------------------
    balance_2008_end = get_repurchase_reserve_balance(2008, balance_type="end")
    balance_2009_end = get_repurchase_reserve_balance(2009, balance_type="end")

    # ------------------------------------------------------------------
    # 3. Calculate the net movement using the *compute_difference* helper
    #    rather than doing raw arithmetic – this enforces at least a two-
    #    hop reasoning chain.
    # ------------------------------------------------------------------
    net_change = compute_difference(balance_2009_end, balance_2008_end)

    # ------------------------------------------------------------------
    # 4. Persist the answer exactly as a plain string (no extra newline).
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(net_change), encoding="utf-8")


if __name__ == "__main__":
    main()
