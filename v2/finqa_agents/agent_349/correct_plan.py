import argparse
from pathlib import Path

# Import the abstractions ("tools") that the eventual agent will have access to
from tools import (
    list_oci_items_for_year,
    get_statutory_tax_rate,
    convert_before_tax_to_net,
)


def compute_net_change_in_aoci(year: int) -> int:
    """Return the net change in AOCI (in millions) for *year*.

    Logic:
        1. Pull the OCI roll-forward line items for *year*.
        2. Keep only those items that *remain in equity* at year-end (i.e.,
           remains_in_equity == 1).  These represent the portion of OCI that
           actually changes the AOCI balance.
        3. Sum their before-tax amounts.
        4. Convert that subtotal to a net-of-tax amount using the statutory
           tax rate for the year.
    """

    # ------------------------------------------------------------------
    # Step 1 + 2 – isolate the relevant OCI line items
    # ------------------------------------------------------------------
    oci_items = list_oci_items_for_year(year)
    equity_items = [item for item in oci_items if item["remains_in_equity"] == 1]

    if not equity_items:
        raise ValueError(f"No equity-affecting OCI items found for {year}.")

    # ------------------------------------------------------------------
    # Step 3 – total before-tax effect
    # ------------------------------------------------------------------
    total_before_tax = sum(item["amount_before_tax"] for item in equity_items)

    # ------------------------------------------------------------------
    # Step 4 – convert to net-of-tax using the statutory rate
    # ------------------------------------------------------------------
    tax_rate = get_statutory_tax_rate(year)
    net_change = convert_before_tax_to_net(total_before_tax, tax_rate)

    return net_change


def main():
    parser = argparse.ArgumentParser(description="Compute net change in AOCI for a given year (in millions).")
    parser.add_argument("--year", type=int, default=2001, help="Year to evaluate. Default is 2001.")
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer = compute_net_change_in_aoci(args.year)

    # Ensure the output directory exists before writing
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()