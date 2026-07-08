import argparse
import os

# Import only the *high-level* tools exposed to the agent
from tools_augmented import (
    get_category_id,
    get_commitment_base_record,
    get_adjustment_values,
    compute_sum,
    compute_ratio,
)


def _effective_commitment_amount(category_id: int, year: int) -> float:
    """Return the *effective* wholesale commitment amount (in $ billions).

    The effective figure = base_amount + sum(all adjustments).
    """
    base_rec = get_commitment_base_record(category_id, year)
    if base_rec is None:
        raise ValueError(f"No base commitment record for category_id={category_id}, year={year}")

    adjustments = get_adjustment_values(base_rec["id"])
    total_adj = compute_sum(adjustments) if adjustments else 0.0
    return base_rec["base_amount_billion"] + total_adj


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2010 / 2009 ratio of wholesale lending-related commitments via augmented tools."
    )
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 ‑ Identify the relevant category (Wholesale Lending)
    # ------------------------------------------------------------------
    category_id = get_category_id("Wholesale Lending")
    if category_id is None:
        raise ValueError("Could not locate the 'Wholesale Lending' category in the database.")

    # ------------------------------------------------------------------
    # STEP 2 ‑ Compute *effective* commitment amounts for each year
    # ------------------------------------------------------------------
    amt_2010 = _effective_commitment_amount(category_id, 2010)
    amt_2009 = _effective_commitment_amount(category_id, 2009)

    # ------------------------------------------------------------------
    # STEP 3 ‑ Compute the ratio (truncate to two decimals)
    # ------------------------------------------------------------------
    ratio_str = compute_ratio(amt_2010, amt_2009, precision=2)

    # ------------------------------------------------------------------
    # STEP 4 ‑ Persist the answer for the evaluator
    # ------------------------------------------------------------------
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w") as f:
        f.write(ratio_str)


if __name__ == "__main__":
    main()
