import argparse
import sys
from typing import List

# Tools provided for the environment
from tools import (
    find_purchase_ids_by_keyword,
    fetch_total_price_mn,
    fetch_allocation_for_category,
    _get_connection,  # internal helper – we use it for a robust fallback
)


def locate_houston_purchase() -> int:
    """Return the *purchase_id* associated with the Houston land / container
    storage facility transaction.

    1. First try the canonical helper `find_purchase_ids_by_keyword` which
       searches the *description* field.
    2. If that yields no result, fall back to scanning the `location` column
       directly (via the shared DB connection helper) for the string
       "houston".  This makes the plan resilient to minor data-entry
       differences between *description* and *location* fields.
    """

    # --- Primary strategy: description keyword search -------------------
    ids: List[int] = find_purchase_ids_by_keyword("houston")
    if ids:
        return ids[0]  # the synthetic DB is expected to have a single match

    # --- Fallback: search by `location` column --------------------------
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT purchase_id
            FROM purchases
            WHERE LOWER(location) LIKE '%houston%'
            ORDER BY purchase_id
            """
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("Could not find the Houston purchase in either description or location columns.")
    return int(row[0])


def compute_percentage(part: float, total: float) -> str:
    """Return `part / total` expressed as a percentage string with one decimal."""
    if total == 0:
        raise ZeroDivisionError("Total amount cannot be zero when computing percentage.")
    pct = round(part / total * 100, 1)
    return f"{pct}%"


def main(output_path: str):
    # 1️⃣  Identify the correct purchase record
    purchase_id = locate_houston_purchase()

    # 2️⃣  Pull numeric values via the provided abstraction tools
    total_price_mn = fetch_total_price_mn(purchase_id)
    in_service_alloc_mn = fetch_allocation_for_category(purchase_id, "in-service real estate")

    # 3️⃣  Compute answer
    answer = compute_percentage(in_service_alloc_mn, total_price_mn)

    # 4️⃣  Persist
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the percent of purchase price allocated to in-service real estate assets (Houston transaction)."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    try:
        main(args.output)
    except Exception as exc:
        sys.stderr.write(str(exc) + "\n")
        sys.exit(1)
