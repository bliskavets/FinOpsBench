import argparse

from tools_augmented import (
    list_available_contract_names,
    fetch_contract_id_by_name,
    fetch_lease_payment_amount,
    fetch_present_value_for_contract,
)


TARGET_CONTRACT_KEYWORD = "Grand Gulf"  # the snippet refers to the Grand Gulf sale & leaseback
TARGET_YEAR_LABEL = "2022"


def select_relevant_contract() -> str:
    """Pick out the contract that contains the keyword 'Grand Gulf' in its name."""
    for name in list_available_contract_names():
        if TARGET_CONTRACT_KEYWORD.lower() in name.lower():
            return name
    raise RuntimeError("Could not locate the relevant contract containing 'Grand Gulf'.")


def compute_percentage(lease_amount_thousands: int, pv_thousands: int) -> str:
    if pv_thousands == 0:
        raise ValueError("Present value cannot be zero.")
    pct = lease_amount_thousands / pv_thousands * 100
    return f"{pct:.1f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the minimum lease payments in 2022 as a percentage of the present value of net minimum lease payments using the augmented tools set."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # Step 1: Identify the correct contract by name
    contract_name = select_relevant_contract()

    # Step 2: Map the contract name to its internal ID
    contract_id = fetch_contract_id_by_name(contract_name)
    if contract_id is None:
        raise RuntimeError(f"Unable to find contract ID for '{contract_name}'.")

    # Step 3: Retrieve the 2022 lease payment amount (in thousands)
    lease_2022 = fetch_lease_payment_amount(contract_id, TARGET_YEAR_LABEL)
    if lease_2022 is None:
        raise RuntimeError("Lease payment for 2022 not found in database.")

    # Step 4: Retrieve the present value (in thousands) for that contract
    pv_net = fetch_present_value_for_contract(contract_id)
    if pv_net is None:
        raise RuntimeError("Present value of net minimum lease payments not found.")

    # Step 5: Compute percentage
    answer = compute_percentage(lease_2022, pv_net)

    # Step 6: Output answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
