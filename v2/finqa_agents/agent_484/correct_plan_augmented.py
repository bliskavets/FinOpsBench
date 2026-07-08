import argparse
import sys
from typing import List

# Import the augmented toolset (higher-level abstractions)
from tools_augmented import (
    find_location_ids_by_city,
    list_purchase_ids_by_location,
    find_category_ids_by_keyword,
    get_allocation_for_purchase_and_category,
    get_purchase_total_price_mn,
)


def choose_single(item_list: List[int], context: str) -> int:
    """Helper – make sure exactly one ID is selected from a list.
    Raises if 0; warns if multiple (takes the first deterministically)."""
    if not item_list:
        raise ValueError(f"No {context} found – cannot proceed.")
    if len(item_list) > 1:
        # Deterministically pick the first to keep behaviour stable, but surface
        # a warning so that unexpected DB changes are visible in logs.
        sys.stderr.write(
            f"[correct_plan_augmented] Warning: Multiple {context}s found; using the first one.\n"
        )
    return item_list[0]


def compute_percentage(part: float, total: float) -> str:
    if total == 0:
        raise ZeroDivisionError("Total price cannot be zero.")
    pct = round(part / total * 100, 1)
    return f"{pct}%"


def main(output_path: str):
    # ──────────────────────────────────────────────────────────────────────
    # 1️⃣  Identify the Houston *location_id*
    # ──────────────────────────────────────────────────────────────────────
    houston_loc_ids: List[int] = find_location_ids_by_city("houston")
    location_id = choose_single(houston_loc_ids, "Houston location_id")

    # ──────────────────────────────────────────────────────────────────────
    # 2️⃣  Retrieve the *purchase_id* for that location
    # ──────────────────────────────────────────────────────────────────────
    purchase_ids = list_purchase_ids_by_location(location_id)
    purchase_id = choose_single(purchase_ids, "purchase_id for Houston")

    # ──────────────────────────────────────────────────────────────────────
    # 3️⃣  Obtain the *category_id* for "in-service real estate assets"
    # ──────────────────────────────────────────────────────────────────────
    category_ids = find_category_ids_by_keyword("in-service real estate")
    category_id = choose_single(category_ids, "category_id for in-service real estate assets")

    # ──────────────────────────────────────────────────────────────────────
    # 4️⃣  Pull the allocation & total price numbers via separate tools
    # ──────────────────────────────────────────────────────────────────────
    allocation_mn = get_allocation_for_purchase_and_category(purchase_id, category_id)
    total_price_mn = get_purchase_total_price_mn(purchase_id)

    # ──────────────────────────────────────────────────────────────────────
    # 5️⃣  Compute the percentage and persist the answer
    # ──────────────────────────────────────────────────────────────────────
    answer = compute_percentage(allocation_mn, total_price_mn)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percent of purchase price allocated to in-service real estate assets for the Houston land & storage purchase (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    try:
        main(args.output)
    except Exception as exc:
        sys.stderr.write(str(exc) + "\n")
        sys.exit(1)
