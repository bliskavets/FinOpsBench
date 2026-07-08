import argparse

from tools import (
    get_identifiable_intangible_assets,
    get_total_purchase_price,
    calculate_ratio,
)


COMPANY_NAME = "Synopsys-Synplicity"  # canonical key used when the DB was generated


def main():
    parser = argparse.ArgumentParser(description="Compute the required percentage answer using the available tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer string.")
    args = parser.parse_args()

    # Step-1: fetch the two monetary figures (in USD) via the provided tools
    intangible_usd = get_identifiable_intangible_assets(COMPANY_NAME)
    total_purchase_usd = get_total_purchase_price(COMPANY_NAME)

    # Step-2: compute percentage (un-rounded) using the helper tool
    percentage = calculate_ratio(intangible_usd, total_purchase_usd)

    # Step-3: round to nearest integer, then format with a percent sign
    final_answer = f"{round(percentage)}%"

    # Persist result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(final_answer)


if __name__ == "__main__":
    main()
