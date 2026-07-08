import argparse
from tools_augmented import (
    list_all_transactions,
    get_transaction_id,
    sum_components_amount,
    compute_percentage,
)

def identify_ecp_ais(transactions):
    """Pick the transaction name that references both *ECP* and *AIS*.

    Falls back to the single stored transaction if ambiguity arises (e.g. the
    DB only has one candidate).
    """
    target = None
    for name in transactions:
        low = name.lower()
        if "ecp" in low and "ais" in low:
            target = name
            break
    if target is None and len(transactions) == 1:
        target = transactions[0]
    if target is None:
        raise ValueError("Could not uniquely identify ECP & AIS transaction.")
    return target


def main():
    parser = argparse.ArgumentParser(
        description="Compute what portion of total consideration was paid immediately in cash (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1. Discover all transactions and isolate the relevant one
    tx_names = list_all_transactions()
    target_name = identify_ecp_ais(tx_names)
    tx_id = get_transaction_id(target_name)

    # 2. Aggregate *immediate cash* components (numerator)
    cash_immediate_thousands = sum_components_amount(
        transaction_id=tx_id,
        component_type="cash",
        payment_timing="immediate",
    )

    # 3. Aggregate *all* consideration components (denominator)
    total_consideration_thousands = sum_components_amount(transaction_id=tx_id)

    # 4. Convert to percentage string with one decimal place
    answer = compute_percentage(cash_immediate_thousands, total_consideration_thousands, decimals=1)

    # 5. Persist answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
