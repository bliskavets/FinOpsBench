import argparse
from tools_augmented import (
    list_all_obligation_type_names,
    get_obligation_type_id,
    get_period_amount,
)


def compute_purchase_obligation_share() -> str:
    """Compute the share (percentage) of purchase obligations in total commitments.

    Retrieval chain (multi-hop):
        1. Enumerate available obligation names so we don’t rely on hard-coding
           the string blindly (list_all_obligation_type_names).
        2. Translate human-readable names into internal IDs
           (get_obligation_type_id).
        3. Fetch the *total* period amount for each obligation ID
           (get_period_amount).
        4. Derive the percentage in Python.
    """

    # --- Step 1: discover what obligation types exist in the DB -------------
    available_names = [name.lower() for name in list_all_obligation_type_names()]

    target_purchase = "purchase obligations"
    target_total = "total"

    if target_purchase not in available_names or target_total not in available_names:
        raise ValueError("Required obligation types are missing from the DB.")

    # --- Step 2: resolve names -> IDs ---------------------------------------
    pur_id = get_obligation_type_id(target_purchase)
    tot_id = get_obligation_type_id(target_total)

    if pur_id is None or tot_id is None:
        raise RuntimeError("Failed to resolve obligation type IDs.")

    # --- Step 3: fetch the *total* amounts for each obligation --------------
    pur_amount = get_period_amount(pur_id, "total")
    tot_amount = get_period_amount(tot_id, "total")

    if pur_amount is None or tot_amount is None:
        raise RuntimeError("Amount rows missing in commitment_amounts table.")

    # --- Step 4: derive the integer percentage ------------------------------
    percentage = round((pur_amount / tot_amount) * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute correct answer using augmented tools.")
    parser.add_argument("--output", required=True, help="File to write the answer string")
    args = parser.parse_args()

    answer = compute_purchase_obligation_share()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
