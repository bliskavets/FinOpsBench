import argparse
from typing import List

from tools_augmented import (
    list_cross_border_components,
    get_component_amount,
    get_metric_value,
)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def compute_cross_border_total(year: int) -> float:
    """Sum component-level rows to obtain the *total* cross-border outstandings.

    Hop 1   – list_cross_border_components(year)
    Hop 1.5 – get_component_amount(year, component)  (looped for each component)
    """
    components: List[str] = list_cross_border_components(year)  # Hop 1
    if not components:
        raise ValueError(f"No cross-border components found for year {year}")

    total = 0.0
    for comp in components:                                 # multiple tool hops
        amt = get_component_amount(year, comp)             # Hop 1.5 (repeated)
        total += amt
    return total


def compute_total_assets(year: int) -> int:
    """Return consolidated total assets (in millions) for the supplied year."""
    cross_border_total = compute_cross_border_total(year)

    # Hop 2 – fetch the relevant percentage metric
    pct_raw = get_metric_value(year, "cross_border_to_total_assets_pct")  # e.g. 5.0 for 5%
    if pct_raw == 0:
        raise ZeroDivisionError("cross_border_to_total_assets_pct is zero – cannot compute total assets")

    total_assets = cross_border_total / (pct_raw / 100.0)
    return int(round(total_assets))


# ---------------------------------------------------------------------------
# Main entry point (CLI)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute consolidated total assets for 2008 using augmented tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    answer_int = compute_total_assets(2008)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()
