import argparse
from typing import List

# Augmented toolset
from tools_augmented import (
    get_contract_id,
    find_loss_id,
    sum_components,
)

# -----------------------------------------------------------------------------
# Constants
# -----------------------------------------------------------------------------
CONTRACT_TYPE = "interest rate swaps"  # the derivative contract in question
TARGET_YEARS: List[int] = [2009, 2008]  # years whose balances must be combined


# -----------------------------------------------------------------------------
# Core logic – multi-hop route to the answer                                    
# -----------------------------------------------------------------------------

def compute_two_year_total(contract_type: str, years: List[int]) -> int:
    """Return the combined balance_kusd for *exactly* the specified fiscal years
    associated with the provided contract type.  The function purposefully
    traverses several indirection layers to demonstrate usage of the richer
    augmented toolset:

        1. map *contract_type* -> *contract_id*
        2. per year
            a. identify *loss_id*
            b. retrieve component-level breakdown & sum it to obtain balance
        3. accumulate the two balances and return the total (in thousands USD)
    """

    # Step 1 – resolve the internal identifier for the contract type.
    contract_id: int = get_contract_id(contract_type)

    total_balance: int = 0

    # Step 2 – iterate over the requested fiscal years and aggregate balances
    for yr in years:
        # 2a – locate the primary-key of the unrealised-loss row for this year
        loss_id: int = find_loss_id(contract_id, yr)

        # 2b – obtain the year’s balance indirectly by summing its components
        #      (this calls an additional DB table and therefore strengthens the
        #      multi-hop nature of the reasoning path)
        balance_kusd: int = sum_components(loss_id)

        total_balance += balance_kusd

    return total_balance


# -----------------------------------------------------------------------------
# CLI Entrypoint
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute combined accumulated OCI balance for 2008 & 2009 (augmented plan)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the computed answer will be written as a plain string.",
    )
    args = parser.parse_args()

    result = compute_two_year_total(CONTRACT_TYPE, TARGET_YEARS)

    with open(args.output, "w") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()
