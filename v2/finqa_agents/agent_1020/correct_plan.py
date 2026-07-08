import argparse

from tools import (
    get_prepaid_income_tax,
    get_indirect_tax_receivables,
    get_total_prepaid_and_other_current_assets,
)

def main(output_path: str):
    """Derive 2012 tax-related assets as a percentage of total current assets & prepaids
    using only the exposed tools (no direct DB access).
    """
    fiscal_year = 2012

    # 1. Gather the two tax–related components for 2012
    prepaid_income_tax = get_prepaid_income_tax(fiscal_year)  # thousands USD
    indirect_tax_recv = get_indirect_tax_receivables(fiscal_year)  # thousands USD

    tax_related_assets = prepaid_income_tax + indirect_tax_recv

    # 2. Obtain the denominator: total prepaid & other current assets
    total_current_assets = get_total_prepaid_and_other_current_assets(fiscal_year)

    # 3. Compute the percentage
    percentage = round((tax_related_assets / total_current_assets) * 100)

    answer = f"{percentage}%"

    # 4. Persist the answer
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the required financial ratio via provided tools.")
    parser.add_argument("--output", required=True, help="Output file to write the answer to.")
    args = parser.parse_args()

    main(args.output)
