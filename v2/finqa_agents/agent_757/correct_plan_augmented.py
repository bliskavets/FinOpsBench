import argparse

from tools_augmented import (
    get_trade_type_code,
    list_trade_amounts,
    sum_amounts,
)


def compute_net_purchase_2018() -> str:
    """Follow a multi-hop reasoning chain—using only the abstracted tools
    provided in *tools_augmented.py*—to derive the net purchase of common
    shares (in millions) for fiscal year 2018.

    Steps:
    1. Discover the internal *type_code* for purchases via keyword search.
    2. Discover the *type_code* for re-issues via keyword search.
    3. Retrieve *all* trade amounts for each category in 2018.
    4. Sum each list separately (another tool hop).
    5. Compute the net value (purchase – re-issue) and format it.
    """

    # 1‒2. Resolve the internal codes through description search
    purchase_code = get_trade_type_code("purchase")     # expected "PUR"
    reissue_code = get_trade_type_code("re-issue")      # expected "REI"

    # 3. Pull individual trade amounts for 2018
    purchase_amounts = list_trade_amounts(2018, purchase_code)
    reissue_amounts = list_trade_amounts(2018, reissue_code)

    # 4. Aggregate via explicit *tool* call
    total_purchased = sum_amounts(purchase_amounts)
    total_reissued = sum_amounts(reissue_amounts)

    # 5. Net purchase
    net = round(total_purchased - total_reissued, 4)

    # Produce a minimal string representation (remove insignificant zeros)
    if net.is_integer():
        return str(int(net))
    else:
        return ("%s" % net).rstrip("0").rstrip(".")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2018 net purchase of common shares using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_net_purchase_2018()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()