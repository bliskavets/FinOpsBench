import argparse
from typing import List

import tools_augmented as ta  # Abstractions over the *augmented* SQLite DB


def _derive_target_years() -> List[int]:
    """Return the fiscal years 2015–2017 that have *both* figures recorded.

    We first discover the metric names that matter and then intersect their
    available fiscal-year lists so that downstream logic can safely assume the
    needed denominators / numerators exist.
    """
    # Step 1 – identify the canonical metric names.  We *could* hard-code them
    # but it is more future-proof to look them up dynamically so the plan still
    # works if the underlying DB renames things (unlikely but possible).
    metric_names = ta.list_available_metrics()

    try:
        comp_metric = next(m for m in metric_names if m.startswith("stock_based_compensation") and not m.endswith("net_of_tax"))
        tax_metric = next(m for m in metric_names if m.startswith("income_tax_benefit_on_stock_comp"))
    except StopIteration as err:
        raise RuntimeError("Required metrics are missing from the database") from err

    # Step 2 – fiscal years in which *each* metric has a value.
    comp_years = set(ta.list_fiscal_years_for_metric(comp_metric))
    tax_years  = set(ta.list_fiscal_years_for_metric(tax_metric))

    common_years = comp_years & tax_years

    # Focus on the audit scope 2015-2017.
    scoped = sorted([yr for yr in {2015, 2016, 2017} if yr in common_years], reverse=True)
    if len(scoped) != 3:
        raise ValueError("Database does not contain complete data for years 2015-2017.")
    return scoped  # e.g. [2017, 2016, 2015]


def _effective_tax_rate(years: List[int]) -> float:
    """Compute |tax benefit| ÷ compensation expense. Assert consistency across years."""
    rates = []
    for yr in years:
        comp = ta.get_stock_based_compensation(yr)
        tax_benefit = ta.get_income_tax_benefit_on_stock_comp(yr)
        if comp == 0:
            raise ZeroDivisionError(f"Compensation expense is zero for {yr} – cannot compute rate.")
        rates.append(abs(tax_benefit) / comp)

    baseline = rates[0]
    if not all(abs(r - baseline) < 1e-9 for r in rates[1:]):
        raise ValueError("Effective tax rate differs across years – data inconsistency.")
    return baseline


def main():
    parser = argparse.ArgumentParser(description="Compute the tax rate applied to stock-based compensation (augmented plan).")
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()

    years = _derive_target_years()
    rate = _effective_tax_rate(years)

    answer = f"{round(rate * 100, 1)}%"  # e.g. "36.4%"

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
