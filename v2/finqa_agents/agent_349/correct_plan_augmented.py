import argparse
from pathlib import Path

# Import the *augmented* toolset
from tools_augmented import (
    list_oci_items_before_tax,
    get_federal_tax_rate,
    get_state_tax_rate,
    calculate_net_after_tax,
)

def compute_net_change_in_aoci_augmented(year: int) -> int:
    """Compute the net change in AOCI (in millions) for the specified *year*.

    Steps (aligned with available tools):
      1. Retrieve OCI line-items that *remain in equity* at year-end.
      2. Sum their *before-tax* amounts.
      3. Obtain federal and state statutory tax rates separately.
      4. Convert the aggregated before-tax total to a net-of-tax figure.
    """

    # Step 1 – OCI items that affect AOCI
    equity_items = list_oci_items_before_tax(year, only_equity_affecting=True)
    if not equity_items:
        raise ValueError(f"No equity-affecting OCI items found for {year}.")

    # Step 2 – Aggregate before-tax amounts
    total_before_tax = sum(item["amount_before_tax"] for item in equity_items)

    # Step 3 – Fetch individual statutory tax components
    federal_rate = get_federal_tax_rate(year)
    state_rate = get_state_tax_rate(year)

    # Step 4 – Convert to net-of-tax
    net_change = calculate_net_after_tax(total_before_tax, federal_rate, state_rate)
    return net_change

def main():
    parser = argparse.ArgumentParser(description="Compute augmented net change in AOCI for a given year (in millions).")
    parser.add_argument("--year", type=int, default=2001, help="Year to evaluate. Default is 2001.")
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer = compute_net_change_in_aoci_augmented(args.year)

    # Ensure directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))

if __name__ == "__main__":
    main()
