import argparse

from tools_augmented import (
    list_espp_offering_ids_for_year,
    get_shares_purchased_in_offering,
    get_weighted_average_share_price_for_year,
    add_numbers,
    multiply_numbers,
    convert_dollars_to_millions,
)


def compute_total_shares_for_year(year: int) -> int:
    """Retrieve all ESPP offering IDs for *year* and aggregate the shares
    purchased across those offerings by repeatedly applying the *add_numbers*
    tool.  We purposefully use the arithmetic helper to enforce a multi-hop
    pathway (in contrast to doing the `sum()` directly in Python)."""

    offering_ids = list_espp_offering_ids_for_year(year)
    if not offering_ids:
        raise ValueError(f"No ESPP offerings found for year {year}.")

    # Initialise the running total with zero shares
    running_total = 0
    for oid in offering_ids:
        shares_in_offering = get_shares_purchased_in_offering(oid)
        running_total = add_numbers(running_total, shares_in_offering)

    return running_total


def compute_cash_received_millions(year: int) -> float:
    """Full pipeline to compute how much cash (in **millions of USD**) the
    company received from employees purchasing shares via the ESPP in *year*.

    Logical steps enforced through tool calls:
      1. Identify offering IDs → shares per offering (multiple hops)
      2. Sum shares using *add_numbers* (extra hop)
      3. Fetch weighted-average price for the calendar year
      4. Multiply shares × price with *multiply_numbers*
      5. Convert dollars → millions through *convert_dollars_to_millions*
    """

    total_shares = compute_total_shares_for_year(year)
    price_per_share = get_weighted_average_share_price_for_year(year)

    total_cash_dollars = multiply_numbers(total_shares, price_per_share)
    total_cash_millions = convert_dollars_to_millions(total_cash_dollars)

    return total_cash_millions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # Question specifically asks for 2009
    result_millions = compute_cash_received_millions(2009)

    # Format exactly with one decimal place as in reference answer ("1.9")
    answer_str = f"{result_millions:.1f}"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
