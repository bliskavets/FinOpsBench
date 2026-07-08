import argparse
from pathlib import Path

# Import the public tools defined in tools.py
from tools import (
    get_contract_expiry_year,
    get_renewal_option_years,
    add_years,
)


def compute_final_contract_year(hotel_name: str) -> int:
    """Follow the step-by-step tool plan to compute the contract end year.

    1. Use get_contract_expiry_year to obtain the base expiry year.
    2. Use get_renewal_option_years to obtain the optional renewal term (years).
    3. Use add_years to add the renewal term to the base expiry year, giving the
       final contract year (inclusive of renewals).
    """
    expiry_year = get_contract_expiry_year(hotel_name)
    if expiry_year is None:
        raise ValueError(f"No expiry year recorded in DB for hotel '{hotel_name}'.")

    renewal_years = get_renewal_option_years(hotel_name)
    # renewal_years tool already returns 0 when there is no renewal option.

    final_year = add_years(expiry_year, renewal_years)
    return final_year


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Compute the final contract year (including renewals) for the specified "
            "Loews hotel using the available tool layer."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the answer string to.")
    args = parser.parse_args()

    target_hotel = "Loews Santa Monica Beach Hotel"
    answer = str(compute_final_contract_year(target_hotel))

    # Persist the answer
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
