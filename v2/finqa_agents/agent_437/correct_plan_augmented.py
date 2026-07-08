import argparse

from tools_augmented import (
    search_canonical_categories,
    list_aliases_for_category,
    resolve_to_canonical,
    get_amount_for_year,
    calculate_difference,
)


KEYWORD = "resell"  # keyword that reliably appears in the target canonical name
YEARS = (2012, 2011)  # (newer, older)

def identify_target_category(db_path: str | None = None) -> str:
    """Return the *canonical* category for securities purchased under agreements to resell.

    Strategy (multi-hop):
      1. Use *search_canonical_categories* with the keyword "resell" to narrow
         down candidates.
      2. Take the first candidate (deterministic order because the tool orders
         alphabetically).  For robustness we then:
      3. Fetch one alias for that canonical category and feed the alias back
         into *resolve_to_canonical* to double-check we can map it to the same
         canonical name.  The function ultimately returns that canonical name.
    """
    # Hop 1 – candidate discovery via keyword search
    candidates = search_canonical_categories(KEYWORD, db_path=db_path)
    if not candidates:
        raise ValueError("No canonical categories matched the keyword 'resell'.")

    canonical = candidates[0]

    # Hop 2 – grab an alias (if available) and resolve it back → canonical
    aliases = list_aliases_for_category(canonical, db_path=db_path)
    if aliases:
        alias_choice = aliases[0]  # deterministic
        resolved = resolve_to_canonical(alias_choice, db_path=db_path)
        if resolved != canonical:
            raise RuntimeError("Alias resolution produced inconsistent canonical name.")
    else:
        # Even if no aliases, still verify self-resolution works
        resolved = resolve_to_canonical(canonical, db_path=db_path)
        assert resolved == canonical, "Self-resolution failed."

    return canonical


def main():
    parser = argparse.ArgumentParser(
        description="Compute the change (in millions) in securities purchased under agreements to resell between 2011 and 2012 using the AUGMENTED toolset."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    parser.add_argument(
        "--db_path",
        default="synthetic_finance.db",
        help="Path to the SQLite database (defaults to synthetic_finance.db)",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the relevant canonical category via helper function.
    # ------------------------------------------------------------------
    canonical_category = identify_target_category(db_path=args.db_path)

    # ------------------------------------------------------------------
    # 2. Retrieve the two yearly amounts (2012 & 2011).
    # ------------------------------------------------------------------
    amount_2012 = get_amount_for_year(canonical_category, YEARS[0], db_path=args.db_path)
    amount_2011 = get_amount_for_year(canonical_category, YEARS[1], db_path=args.db_path)

    # ------------------------------------------------------------------
    # 3. Compute the difference (2012 – 2011)
    # ------------------------------------------------------------------
    change = calculate_difference(amount_2012, amount_2011)

    # ------------------------------------------------------------------
    # 4. Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(str(change))


if __name__ == "__main__":
    main()
