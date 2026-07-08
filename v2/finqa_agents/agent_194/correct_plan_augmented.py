import argparse
from typing import Tuple

# Import augmented toolset
from tools_augmented import (
    find_contract_id,
    get_balance_record,
    convert_to_dollars,
    subtract,
)


def _get_balance_in_thousands(contract_id: int, year: int) -> int:
    """Return balance for (contract, year) expressed in *thousands* of dollars."""
    balance_amount, unit_code = get_balance_record(contract_id, year)

    # Convert whatever units are stored in the DB to plain dollars first
    dollars = convert_to_dollars(balance_amount, unit_code)

    # Express in thousands for comparability with the reported figures
    thousands = dollars // 1000  # integer division is fine – data are multiples of 1,000
    return thousands


def main():
    parser = argparse.ArgumentParser(
        description="Compute net change in AOCI balance from 2008 to 2009 using augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Resolve the contract we care about ---------------------------------
    contract_name = "interest rate swaps"
    contract_id = find_contract_id(contract_name)

    # Step 2: Fetch the relevant balances expressed in thousands ------------------
    bal_2009_k = _get_balance_in_thousands(contract_id, 2009)
    bal_2008_k = _get_balance_in_thousands(contract_id, 2008)

    # Step 3: Compute net change (2009 minus 2008) --------------------------------
    net_change_k = subtract(bal_2009_k, bal_2008_k)

    # Step 4: Persist the result ---------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(net_change_k))


if __name__ == "__main__":
    main()
