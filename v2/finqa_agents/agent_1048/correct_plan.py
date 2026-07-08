import argparse
from typing import List

import tools  # The abstraction layer that exposes database-backed helper functions


def _effective_tax_rate(years: List[int]) -> float:
    """Compute the effective tax rate on stock-based compensation for *years*.

    The rate for a single year is defined as:
        rate = |income_tax_benefit| / compensation_expense

    We verify that the rate is identical for all years provided and then
    return it as a floating-point number (e.g. 0.364). If the rates differ the
    scenario’s accounting assumption would be violated and we raise.
    """
    calculated_rates = []
    for yr in years:
        comp_exp = tools.get_stock_compensation_expense(yr)  # pre-tax expense
        tax_benefit = tools.get_income_tax_benefit(yr)       # normally negative
        if comp_exp == 0:
            raise ZeroDivisionError(f"Compensation expense is zero for {yr} – cannot compute rate.")
        calculated_rates.append(abs(tax_benefit) / comp_exp)

    # Sanity-check: all years should show the same rate within a tiny tolerance.
    first = calculated_rates[0]
    if not all(abs(r - first) < 1e-9 for r in calculated_rates[1:]):
        raise ValueError("Effective tax rate is not consistent across years – data quality issue.")

    return first


def main():
    parser = argparse.ArgumentParser(description="Derive the tax rate applied to stock-based compensation.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()

    # Step 1: discover which fiscal years are present so the logic stays robust
    # even if the underlying DB schema is later augmented with more years.
    years = tools.list_available_years()

    # For the specific audit question we only care about 2015-2017; filter them
    # in descending order as returned by the helper. If any are missing we fail
    # fast to surface the issue.
    target_years = [yr for yr in years if yr in {2015, 2016, 2017}]
    if len(target_years) != 3:
        raise ValueError("Expected data for fiscal years 2015, 2016 and 2017.")

    rate = _effective_tax_rate(target_years)  # e.g. 0.364

    # Convert to percentage with a single decimal place, matching disclosure.
    answer = f"{round(rate * 100, 1)}%"  # → "36.4%"

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()