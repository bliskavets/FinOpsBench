import argparse

from tools import (
    list_financing_categories,
    get_financing_amount,
    compute_ratio,
)


def main():
    parser = argparse.ArgumentParser(
        description="Use available tools to compute the ratio of securities borrowed to securities loaned for 2008."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Discover which financing categories exist for 2008.        
    # ------------------------------------------------------------------
    categories_2008 = list_financing_categories(2008)

    # Identify the exact canonical names for the two categories we need.
    # This makes the solution robust if naming variations exist.
    target_borrowed = None
    target_loaned = None

    for cat in categories_2008:
        norm = cat.lower().strip()
        if norm == "securities borrowed":
            target_borrowed = cat  # preserve original spelling in DB
        elif norm == "securities loaned":
            target_loaned = cat

    if target_borrowed is None or target_loaned is None:
        raise RuntimeError(
            "Required financing categories ('securities borrowed' and 'securities loaned') were not found for 2008."
        )

    # ------------------------------------------------------------------
    # Step 2: Fetch the monetary amounts (in millions).                  
    # ------------------------------------------------------------------
    borrowed_amount = get_financing_amount(2008, target_borrowed)
    loaned_amount = get_financing_amount(2008, target_loaned)

    # ------------------------------------------------------------------
    # Step 3: Compute the ratio and round to one decimal place.          
    # ------------------------------------------------------------------
    ratio = compute_ratio(borrowed_amount, loaned_amount, decimal_places=1)

    # ------------------------------------------------------------------
    # Step 4: Persist the result.                                        
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
