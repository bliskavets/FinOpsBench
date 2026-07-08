import argparse

from tools_augmented import (
    get_valuation_method_id,
    get_inventory_category_id,
    get_net_inventory_amount,
    compute_percentage_change,
)


def generate_answer() -> str:
    """Follow a multi-hop reasoning chain to compute the required percentage.

    Steps
    -----
    1. Resolve the internal IDs for the valuation methods "fifo" and "lifo".
    2. Resolve the internal ID for the inventory category "merchandise".
    3. Fetch the *net* inventory amounts for fiscal-year 2013 for both
       valuation methods.
    4. Compute the percentage change from FIFO-net to LIFO-net.
    5. Format the result to one decimal place followed by a percent sign.
    """

    year = 2013

    # Hop 1: Translate human terms to DB IDs
    fifo_id = get_valuation_method_id("fifo")
    lifo_id = get_valuation_method_id("lifo")
    merch_cat_id = get_inventory_category_id("merchandise")

    # Hop 2: Retrieve the NET inventory balances
    fifo_amount = get_net_inventory_amount(year, fifo_id, merch_cat_id)
    lifo_amount = get_net_inventory_amount(year, lifo_id, merch_cat_id)

    # Hop 3: Perform arithmetic
    pct_increase = compute_percentage_change(fifo_amount, lifo_amount)

    # Present with a single decimal (matches disclosure convention)
    return f"{pct_increase:.1f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage increase in inventory balance due to LIFO adoption for 2013 using augmented tool set."
    )
    parser.add_argument("--output", required=True, help="Destination file for the final answer")
    args = parser.parse_args()

    answer = generate_answer()

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
