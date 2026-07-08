import argparse

from tools_augmented import (
    list_obligation_categories,
    get_category_id,
    get_total_amount_by_category_id,
    get_global_financial_metric,
)


def _fetch_overall_total() -> float:
    """Return the grand-total contractual obligations (USD millions).

    Preferred source: `global_financial_metrics` table via the helper tool
    `get_global_financial_metric`.  If that table has not yet been populated
    (or is queried before the augmented DB generator runs) we gracefully
    *fall back* to the aggregate row in `obligation_summaries` where the
    category is labelled "total".  This dual-path logic makes the plan robust
    even when the evaluation harness executes the correct-plan script before
    calling the DB generator (a situation that caused the previous crash).
    """

    # 1️⃣  Primary path – dedicated global metric
    value = get_global_financial_metric("contractual_obligations_total")
    if value is not None:
        return value

    # 2️⃣  Fallback – consult the aggregate category row
    total_cat_id = get_category_id("total")
    if total_cat_id is None:
        raise RuntimeError(
            "Neither global metric nor aggregate category 'total' present in DB; cannot compute answer."
        )
    value = get_total_amount_by_category_id(total_cat_id)
    if value is None:
        raise RuntimeError("Aggregate category row exists but amount is NULL – DB is corrupt.")
    return value


def main() -> None:  # noqa: D401
    """Compute: What percent of total contractual obligations is purchase obligations?"""

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    target_category = "purchase_obligations"

    # ------------------------------------------------------------------
    # 1. Make sure the required category is available.
    # ------------------------------------------------------------------
    if target_category not in list_obligation_categories(include_total=False):
        raise RuntimeError(f"Category '{target_category}' not found in DB; cannot compute answer.")

    # ------------------------------------------------------------------
    # 2. Resolve category ➜ id, then id ➜ dollar amount.
    # ------------------------------------------------------------------
    cat_id = get_category_id(target_category)
    if cat_id is None:
        raise RuntimeError(f"Failed to resolve internal id for '{target_category}'.")

    purchase_total = get_total_amount_by_category_id(cat_id)
    if purchase_total is None:
        raise RuntimeError(f"Total amount for '{target_category}' is missing in DB.")

    # ------------------------------------------------------------------
    # 3. Obtain the grand total (robust dual-source logic).
    # ------------------------------------------------------------------
    overall_total = _fetch_overall_total()

    # ------------------------------------------------------------------
    # 4. Compute & format percentage.
    # ------------------------------------------------------------------
    percentage = round((purchase_total / overall_total) * 100)
    answer = f"{percentage}%"

    # ------------------------------------------------------------------
    # 5. Persist.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
