import argparse
from tools_augmented import (
    list_share_categories,
    get_category_id,
    fetch_year_end_balance,
    compute_balance_change,
)


TARGET_CATEGORY_KEY_PHRASE = "nonvested incentive/performance unit shares"
START_YEAR = 2013
END_YEAR = 2014


def identify_precise_category_name() -> str:
    """Locate the exact category name in the DB that matches our target phrase.

    We deliberately go through *all* available category names to illustrate an
    extra reasoning hop, instead of hard-coding the string that is already
    known. This mimics how an agent would have to identify the relevant entry
    among many distractors.
    """
    for name in list_share_categories():
        if TARGET_CATEGORY_KEY_PHRASE.lower() in name.lower():
            return name
    raise ValueError("Target share category was not found in the database.")


def main():
    parser = argparse.ArgumentParser(
        description="Derive the change in balance for non-vested incentive/performance unit shares (augmented environment)."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # Step 1 – Discover the *exact* category label present in the DB.
    category_name = identify_precise_category_name()

    # Step 2 – Translate human name to internal category_id (one hop).
    category_id = get_category_id(category_name)

    # Step 3 – Pull year-end balances for both years (second hop).
    start_balance = fetch_year_end_balance(category_id, START_YEAR)
    end_balance = fetch_year_end_balance(category_id, END_YEAR)

    # Step 4 – Compute the net change.
    change_manual = end_balance - start_balance

    # Validation via helper that combines internal logic (optional third hop).
    change_via_helper = compute_balance_change(category_name, START_YEAR, END_YEAR)
    assert change_manual == change_via_helper, "Mismatch between manual and helper computation!"

    # Step 5 – Persist the result.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change_manual))


if __name__ == "__main__":
    main()
