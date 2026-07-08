import argparse

from tools_augmented import (
    find_categories_containing,
    get_category_grouping,
    get_financing_amount,
    compute_ratio,
)


def _pick_collateralized_category(candidates):
    """Given a list of *candidates* category names, return the first one that
    belongs to the 'collateralized_financing' grouping.
    This helper introduces an additional reasoning hop that leverages the
    get_category_grouping() tool.
    """
    for cat in candidates:
        try:
            grouping = get_category_grouping(cat)
        except ValueError:
            # Skip if the category mysteriously disappeared between calls
            continue
        if grouping == "collateralized_financing":
            return cat
    raise RuntimeError("No collateralized_financing category found in candidates: " + ", ".join(candidates))


def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of securities borrowed to securities loaned for 2008 using the augmented tool set."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Discover candidate categories via fuzzy keyword search.
    # ------------------------------------------------------------------
    borrowed_candidates = find_categories_containing("borrowed")
    loaned_candidates = find_categories_containing("loaned")

    # ------------------------------------------------------------------
    # Step 2: Among the fuzzy matches, retain only those that are part of
    #         the 'collateralized_financing' grouping.  This demonstrates
    #         usage of an additional (distracting yet useful) tool.
    # ------------------------------------------------------------------
    borrowed_category = _pick_collateralized_category(borrowed_candidates)
    loaned_category = _pick_collateralized_category(loaned_candidates)

    # ------------------------------------------------------------------
    # Step 3: Fetch the annual financing amounts for 2008.
    # ------------------------------------------------------------------
    borrowed_amount = get_financing_amount(2008, borrowed_category)
    loaned_amount = get_financing_amount(2008, loaned_category)

    # ------------------------------------------------------------------
    # Step 4: Compute the desired ratio, rounded to a single decimal place.
    # ------------------------------------------------------------------
    ratio = compute_ratio(borrowed_amount, loaned_amount, decimal_places=1)

    # ------------------------------------------------------------------
    # Step 5: Persist the result so that the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
