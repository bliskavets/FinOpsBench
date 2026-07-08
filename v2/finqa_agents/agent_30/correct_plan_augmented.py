import argparse
from pathlib import Path

from tools_augmented import (
    list_available_years,
    list_receivable_components,
    get_receivable_component_amount,
    compute_sum,
    calculate_percentage_change,
)


# ---------------------------------------------------------------------------
# Helper logic specific to the golden path
# ---------------------------------------------------------------------------

_INCLUDE_IN_TOTAL = {"billed", "unbilled"}  # components that form the gross total


def _compute_gross_trade_receivables(year: int) -> float:
    """Return the *gross* (pre-allowance) trade-receivables balance for a
    given year.  In the underlying dataset this is the sum of the *billed*
    and *unbilled* components.  Any other components (e.g., allowance) are
    deliberately ignored because the table in the original scenario defined
    *total trade receivables* as the simple sum of those two elements.
    """
    # Discover which components exist – makes the code resilient if schema
    # changes in the future and keeps the reasoning agent-compatible.
    components = list_receivable_components(year)

    wanted = [c for c in components if c in _INCLUDE_IN_TOTAL]
    if len(wanted) != len(_INCLUDE_IN_TOTAL):
        missing = _INCLUDE_IN_TOTAL.difference(wanted)
        raise ValueError(f"Expected components {missing} not found for year {year}")

    values = [get_receivable_component_amount(year, comp) for comp in wanted]
    return compute_sum(values)


# ---------------------------------------------------------------------------
# Main pipeline mirroring the reasoning chain an agent should discover
# ---------------------------------------------------------------------------

def main() -> str:
    years = list_available_years()
    if len(years) < 2:
        raise ValueError("Need at least two fiscal years to compute change.")

    # Use the latest two chronological years
    years_sorted = sorted(years)
    prior_year, current_year = years_sorted[-2], years_sorted[-1]

    current_total = _compute_gross_trade_receivables(current_year)
    prior_total = _compute_gross_trade_receivables(prior_year)

    pct_raw = calculate_percentage_change(current_total, prior_total)
    pct_rounded = round(pct_raw, 1)

    return f"{pct_rounded}%"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = main()
    Path(args.output).write_text(answer + "\n", encoding="utf-8")
