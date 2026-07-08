import argparse

from tools import (
    get_annual_depreciation_expense,
    get_standard_contract_term,
)


def main() -> None:
    """Compute the total depreciation expense for a 10-year contract term.

    The logic intentionally mirrors a reasoning chain an agent would have to
    follow:
        1. Retrieve the *annual* depreciation expense for the target segment
           (in millions of dollars).
        2. Retrieve the *standard* contract term for that segment (years).
        3. Multiply the two to arrive at the total expense over the contract
           horizon.
    """

    parser = argparse.ArgumentParser(
        description="Derive total depreciation expense for the Electronics and Performance Materials segment over its standard contract term.",
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    segment_name = "Electronics and Performance Materials"

    # Step 1: annual depreciation (absolute value, in millions of USD)
    annual_expense = get_annual_depreciation_expense(segment_name)

    # Step 2: typical contract length for the segment (years)
    contract_years = get_standard_contract_term(segment_name)

    # Step 3: aggregate over the full term
    total_expense = annual_expense * contract_years

    # Persist the numeric answer as plain text
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(total_expense))


if __name__ == "__main__":
    main()
