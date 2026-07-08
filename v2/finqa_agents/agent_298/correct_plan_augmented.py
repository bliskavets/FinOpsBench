import argparse
import os

from tools_augmented import (
    list_compensation_components,
    compute_sum,
    get_tax_benefit_amount,
    absolute_value,
    compute_rate,
)

def derive_income_tax_rate_augmented(year: int = 2015) -> str:
    """Derive the income-tax benefit rate for stock-based compensation.

    Multi-hop path using the *augmented* tool set:
      1. list_compensation_components – fetch each component for the year.
      2. compute_sum                 – aggregate those component amounts.
      3. get_tax_benefit_amount      – retrieve the (negative) benefit.
      4. absolute_value              – convert benefit to a positive magnitude.
      5. compute_rate                – numerator / denominator * 100.

    The final answer is formatted with one decimal place and a trailing % sign.
    """
    # Hop 1: retrieve each component and its amount
    components = list_compensation_components(year)
    amounts = [amt for _comp, amt in components]

    # Hop 2: aggregate the component amounts to total stock compensation
    total_compensation = compute_sum(amounts)

    # Hop 3: get the (negative) income-tax benefit for stock compensation
    tax_benefit_raw = get_tax_benefit_amount(year, "stock_comp")

    # Hop 4: convert benefit to its absolute value
    tax_benefit = absolute_value(tax_benefit_raw)

    # Hop 5: compute the rate (percentage)
    rate_pct = compute_rate(tax_benefit, total_compensation, as_percentage=True)

    return f"{rate_pct:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute income-tax benefit rate (augmented plan)")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = derive_income_tax_rate_augmented()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()