import argparse

from tools_augmented import (
    list_guarantee_categories,
    list_guarantee_types,
    get_guarantee_balance,
    percentage_change,
)

# ---------------------------------------------------------------------------
# Constant – the guarantee we care about for the question
# ---------------------------------------------------------------------------
TARGET_GUARANTEE = "stable value protection"


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _locate_category_for_target() -> str | None:
    """Return the *first* category that includes our target guarantee.

    The augmented database groups guarantees by category.  Discovering this
    linkage is *not strictly necessary* to compute the final percentage change
    but performing the exploration mimics the sort of multi-hop reasoning an
    agent might exercise.
    """
    for cat in list_guarantee_categories():
        try:
            types_in_cat = list_guarantee_types(cat)
        except Exception:
            # In the unlikely event a category query fails, skip gracefully.
            continue
        if any(t.lower() == TARGET_GUARANTEE.lower() for t in types_in_cat):
            return cat
    # If we reach here, the guarantee is not tied to any category (unlikely)
    return None


# ---------------------------------------------------------------------------
# Main reference solution
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Compute the percentage change for *stable value protection* (2012→2013).

    The steps mirror a plausible reasoning chain:
      1. (Exploration) Identify the category containing the guarantee type
         – purely informational.
      2. Retrieve the 2013 balance.
      3. Retrieve the 2012 balance.
      4. Compute and format the percentage change.
      5. Persist the answer so the evaluation harness can compare it.
    """

    parser = argparse.ArgumentParser(
        description="Reference solution leveraging the *augmented* tool set."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  (Optional) Discover the category – demonstrates multi-hop usage
    # ------------------------------------------------------------------
    _ = _locate_category_for_target()  # Value is not strictly needed downstream

    # ------------------------------------------------------------------
    # 2️⃣ & 3️⃣  Fetch balances for the target guarantee
    # ------------------------------------------------------------------
    balance_2013 = get_guarantee_balance(TARGET_GUARANTEE, 2013)
    balance_2012 = get_guarantee_balance(TARGET_GUARANTEE, 2012)

    # ------------------------------------------------------------------
    # 4️⃣  Compute percentage change, rounded to one decimal place
    # ------------------------------------------------------------------
    answer_str = percentage_change(balance_2013, balance_2012, precision=1)

    # ------------------------------------------------------------------
    # 5️⃣  Persist answer for the evaluator
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()
