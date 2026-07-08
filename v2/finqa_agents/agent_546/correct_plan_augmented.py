import argparse
from typing import List

# Import augmented toolset ----------------------------------------------------
from tools_augmented import (
    get_merger_id,
    list_instruments_for_merger,
    get_instrument_info,
    list_coupon_ids,
    get_coupon_details,
    compute_annual_interest,
)

# -----------------------------------------------------------------------------
# Helper functions -------------------------------------------------------------
# -----------------------------------------------------------------------------

def _select_relevant_coupon(coupon_ids: List[int]) -> int:
    """Heuristic to pick the *relevant* coupon row out of potentially many
    attached to an instrument.

    For the Certegy notes there are two coupon rows:
        1) type = "fixed", rate = 4.75  (the one we need)
        2) type = "floating", rate = 0.0 (a distractor)

    We therefore keep only coupons whose *type* is 'fixed'.  If several fixed
    coupons existed we would simply take the first (any of them would share the
    same 4.75 % in our dataset).  The function raises if no fixed coupon can be
    found – this would signal an unexpected DB mutation.
    """
    for cid in coupon_ids:
        details = get_coupon_details(cid)
        if details["type"].lower() == "fixed":
            return cid
    raise RuntimeError("No fixed coupon row available for selected instrument.")


# -----------------------------------------------------------------------------
# Core solver ------------------------------------------------------------------
# -----------------------------------------------------------------------------

def solve_question() -> str:
    """Compute the yearly interest expense (in millions of USD) associated with
    the unsecured notes issued in the Certegy merger.

    Multi-step reasoning chain (mirrors what an agent should do):
        1. Convert merger name → merger_id        (get_merger_id)
        2. merger_id      → instrument_id(s)      (list_instruments_for_merger)
        3. instrument_id  → (principal, …)        (get_instrument_info)
        4. instrument_id  → coupon_id(s)          (list_coupon_ids)
        5. coupon_id      → rate_percent          (get_coupon_details)
        6. principal + rate → annual interest     (compute_annual_interest)
        7. Aggregate across all instruments (only one in current dataset).
    """

    # 1. Locate the merger row
    merger_id = get_merger_id("Certegy")
    if merger_id is None:
        raise RuntimeError("Could not locate merger named 'Certegy'.")

    # 2. Instruments that stem from that merger
    instrument_ids: List[int] = list_instruments_for_merger(merger_id)
    if not instrument_ids:
        raise RuntimeError("No instruments linked to the 'Certegy' merger found.")

    total_interest_musd: float = 0.0

    for instr_id in instrument_ids:
        # 3. Pull principal amount
        instr_info = get_instrument_info(instr_id)
        principal = instr_info["principal_musd"]

        # 4. Identify coupon schedule rows (fixed only)
        fixed_coupon_ids = list_coupon_ids(instr_id, coupon_type="fixed")
        if not fixed_coupon_ids:
            # If there are no explicit 'fixed' types, fall back to all coupons
            fixed_coupon_ids = list_coupon_ids(instr_id)

        # 5. Choose the relevant coupon (prefer fixed)
        coupon_id = _select_relevant_coupon(fixed_coupon_ids)
        coupon_details = get_coupon_details(coupon_id)
        rate_percent = coupon_details["rate_percent"]

        # 6. Compute per-instrument annual interest
        interest = compute_annual_interest(principal, rate_percent)
        total_interest_musd += interest

    # 7. Format answer with single decimal digit just like the reference "9.5"
    return f"{total_interest_musd:.1f}"


# -----------------------------------------------------------------------------
# CLI entry-point --------------------------------------------------------------
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Derive yearly interest expense associated with Certegy merger notes (augmented DB/tools)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the computed answer will be written.",
    )
    args = parser.parse_args()

    answer = solve_question()
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
