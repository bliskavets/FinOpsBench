import argparse
from statistics import mean
from typing import List

# Import the *augmented* tool-set.  These are the ONLY permitted
# interfaces to the underlying database.
from tools_augmented import (
    list_cash_conversion_cycle_components,
    list_years_for_metric,
    get_metric_value,
)


###############################################################################
# Helper functions – compose the low-level tools into higher-level operations
###############################################################################

def _get_common_years(metric_names: List[str]) -> List[int]:
    """Return the set-intersection of fiscal years that *all* metrics share.

    Example
    -------
    >>> _get_common_years(["DSO", "DIO", "DPO"])
    [2015, 2016, 2017]
    """
    year_sets = [set(list_years_for_metric(m)) for m in metric_names]
    common = set.intersection(*year_sets)
    return sorted(common)


def _compute_ccc_for_year(year: int, components: List[str]) -> float:
    """Compute Cash Conversion Cycle (CCC) for a given *year*.

    Formula: CCC = DSO + DIO – DPO
    NB: DPO is stored in the DB as a *positive* number of days, so we subtract it.
    """
    # Mapping name → value for the requested year.
    vals = {m: get_metric_value(m, year) for m in components}
    return vals["DSO"] + vals["DIO"] - vals["DPO"]


def compute_average_cash_conversion_cycle() -> float:
    """Derive the three-year average CCC using ONLY the exposed tools."""
    components = list_cash_conversion_cycle_components()  # ["DSO", "DIO", "DPO"]

    # Identify the fiscal years for which *all* three component metrics exist.
    years = _get_common_years(components)
    if not years:
        raise RuntimeError("No overlapping years found for CCC computation.")

    # Compute CCC per year and aggregate.
    ccc_values = [_compute_ccc_for_year(y, components) for y in years]

    # Arithmetic mean rounded to one decimal place (per reference answer)
    return round(mean(ccc_values), 1)


###############################################################################
# CLI entry-point – writes the answer into --output
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Compute the average cash conversion cycle using the augmented tool-set.")
    parser.add_argument("--output", required=True, help="File path to write the answer to.")
    args = parser.parse_args()

    answer = compute_average_cash_conversion_cycle()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
