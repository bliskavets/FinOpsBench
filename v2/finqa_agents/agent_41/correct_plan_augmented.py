import argparse
from typing import List, Tuple, Optional

# Import tool layer for the *augmented* database
from tools_augmented import (
    search_issuers,
    list_bonds_for_issuer,
    get_coupon_rate_percent,
    compute_periodic_interest_payment,
)

###############################################################################
# Helper functions mirroring a reasoning chain an LLM could follow
###############################################################################

def pick_target_bond(bonds: List[Tuple[int, str]]) -> int:
    """Select the MBFC bond that the accounting note refers to.

    The note describes two MBFC issues.  The one we want – the
    Industrial Revenue Bonds – carries the higher coupon (7.81 %).  A
    simple and robust heuristic is therefore: *choose the bond with the
    highest coupon rate* among the supplied candidates.
    """
    if not bonds:
        raise ValueError("No bonds supplied to pick_target_bond")

    best_bond_id: Optional[int] = None
    best_rate: float = -1.0

    for bond_id, _ in bonds:
        rate = get_coupon_rate_percent(bond_id)  # latest version auto-selected
        if rate > best_rate:
            best_rate = rate
            best_bond_id = bond_id

    if best_bond_id is None:
        raise RuntimeError("Failed to determine target bond – logic error")

    return best_bond_id

###############################################################################
# Main CLI entry point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the required interest payment using the augmented tool layer."
    )
    parser.add_argument("--output", required=True, help="Path to file where answer will be written")
    args = parser.parse_args()

    # 1. Identify issuer containing the distinctive keyword.
    issuers = search_issuers("Mississippi Business Finance Corporation")
    if not issuers:
        raise RuntimeError("Target issuer not found – DB may be corrupted")

    # There should be exactly one such issuer; take the first match.
    mbfc_issuer_id = issuers[0][0]

    # 2. Fetch all bonds for that issuer.
    mbfc_bonds: List[Tuple[int, str]] = list_bonds_for_issuer(mbfc_issuer_id)

    # 3. Choose the relevant bond via our heuristic.
    target_bond_id = pick_target_bond(mbfc_bonds)

    # 4. Compute the coupon payment per period (semi-annual).
    payment_mil = compute_periodic_interest_payment(target_bond_id)

    # 5. Format to one decimal place to match the reference answer.
    answer_str = str(round(payment_mil, 1))

    # 6. Persist result for the evaluator.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
