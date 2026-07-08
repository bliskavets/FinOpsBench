import argparse
from pathlib import Path

# Import ONLY from the augmented tool layer
from tools_augmented import (
    get_hotel_id,
    get_latest_contract_id,
    get_contract_expiry_year_by_id,
    get_primary_renewal_years,
    add_years,
)


def compute_final_contract_year_augmented(hotel_name: str) -> int:
    """Derive the final contract year using the multi-hop augmented tool chain.

    Logical steps (each step corresponds to *one* tool call):
        1. Resolve the hotel name to its internal numeric ID.
        2. Fetch the most recent contract associated with that hotel.
        3. Obtain the base expiry year of that contract.
        4. Retrieve the primary (first-sequence) renewal length in years.
        5. Add the renewal term to the base expiry year.
    """
    # Step 1: hotel name –> hotel_id
    hotel_id = get_hotel_id(hotel_name)

    # Step 2: hotel_id –> latest contract_id
    contract_id = get_latest_contract_id(hotel_id)

    # Step 3: contract_id –> base expiry year
    expiry_year = get_contract_expiry_year_by_id(contract_id)

    # Step 4: contract_id –> renewal length (years)
    renewal_years = get_primary_renewal_years(contract_id)

    # Step 5: arithmetic utility to obtain the final year (inclusive of renewals)
    final_year = add_years(expiry_year, renewal_years)

    return final_year


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the final contract year (including renewals) for a given Loews hotel using the AUGMENTED tool set."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer string to.")
    args = parser.parse_args()

    target_hotel = "Loews Santa Monica Beach Hotel"
    answer = str(compute_final_contract_year_augmented(target_hotel))

    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
