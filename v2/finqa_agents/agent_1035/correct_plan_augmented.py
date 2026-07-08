import argparse
from pathlib import Path
from typing import List

from tools_augmented import (
    list_reorganizations,
    get_reorganization_id,
    get_component_amount,
    get_total_purchase_consideration,
)


TARGET_COMPANY_SUBSTR = "visa inc"  # lower-case substring to identify correct reorganization
TARGET_COMPONENT_NAME = "Visa Inc. common stock"  # exact component display name


def _find_target_reorganization() -> str:
    """Return the *name* of the Visa reorganization we care about.

    We purposely do *not* hard-code the full reorg name with its fancy dash so
    that the logic involves at least one exploratory step (listing & picking).
    """
    all_reorgs: List[str] = list_reorganizations()
    # Choose the first reorg whose name includes "visa inc" (case-insensitive)
    matches = [name for name in all_reorgs if TARGET_COMPANY_SUBSTR in name.lower()]
    if not matches:
        raise ValueError("Could not locate Visa Inc. reorganization in DB.")
    # If multiple matched (unlikely), take the lexicographically first one
    matches.sort()
    return matches[0]


def compute_common_stock_percentage() -> str:
    """Compute the % of purchase consideration allocated to Visa Inc. common stock."""

    # 1. Identify the correct reorganization row (multi-hop: list → select ID)
    visa_reorg_name = _find_target_reorganization()
    reorg_id = get_reorganization_id(visa_reorg_name)
    if reorg_id is None:
        raise RuntimeError("Internal error: reorg ID lookup failed for " + visa_reorg_name)

    # 2. Retrieve monetary amounts
    common_stock_amount = get_component_amount(reorg_id, TARGET_COMPONENT_NAME)
    if common_stock_amount is None:
        raise ValueError("Could not find component amount for Visa Inc. common stock.")

    total_amount = get_total_purchase_consideration(reorg_id)
    if total_amount == 0:
        raise ZeroDivisionError("Total purchase consideration is zero, cannot compute percentage.")

    # 3. Calculate proportion
    percentage = common_stock_amount / total_amount * 100.0
    return f"{percentage:.1f}%"


def main(output_path: str):
    answer = compute_common_stock_percentage()

    # Ensure directory exists & persist answer
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – compute Visa common-stock allocation %"
    )
    parser.add_argument("--output", required=True, help="Path to output file for the answer")
    args = parser.parse_args()
    main(args.output)
