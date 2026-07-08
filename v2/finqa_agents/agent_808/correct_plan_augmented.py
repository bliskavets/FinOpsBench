import argparse

from tools_augmented import (
    get_brand_id,
    get_latest_divestiture_transaction_id,
    get_transaction_amount_in_mn,
)

"""
correct_plan_augmented.py
=========================
This script demonstrates the *ideal* chain-of-thought an agent should follow
when interacting with the **augmented** tool set to answer the question:

    "what was the percentage gain on the sale of starter brand business?"

Because the underlying database is normalised, an agent has to take several
hops:

1.  brand name → brand_id                         (get_brand_id)
2.  brand_id → latest divestiture transaction_id  (get_latest_divestiture_transaction_id)
3.  transaction_id → proceeds & gain amounts      (get_transaction_amount_in_mn)
4.  compute percentage gain                       (simple math)

The percentage gain is defined as:

        gain / (proceeds − gain) * 100

All monetary figures are expressed in **millions of USD**, so units cancel
out.  The final value is rounded to the nearest whole percent to match
standard financial reporting (expected answer: "91%").
"""


def compute_percentage_gain(brand: str) -> str:
    """Return the percentage gain (rounded to whole percent) for *brand*."""
    # Hop 1: brand → brand_id
    brand_id = get_brand_id(brand)

    # Hop 2: brand_id → latest divestiture transaction_id
    tx_id = get_latest_divestiture_transaction_id(brand_id)

    # Hop 3: transaction_id → monetary amounts
    proceeds = get_transaction_amount_in_mn(tx_id, "proceeds")
    gain = get_transaction_amount_in_mn(tx_id, "gain")

    # Hop 4: simple arithmetic
    cost_basis = proceeds - gain
    if cost_basis == 0:
        raise ZeroDivisionError("Cost basis is zero; cannot compute percentage gain.")

    pct = (gain / cost_basis) * 100
    pct_rounded = round(pct)
    return f"{pct_rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage gain on Starter brand sale using augmented tools.")
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = compute_percentage_gain("Starter")

    # Persist answer for evaluation
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()