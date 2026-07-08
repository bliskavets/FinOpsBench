import argparse
from tools_augmented import (
    list_all_entities,
    search_entities_by_keyword,
    get_entity_type,
    get_fiscal_year_end_date,
    get_cumulative_basis_value,
    calculate_percentage_return,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
START_YEAR = 2006
END_YEAR = 2011
_CANONICAL_APPLE_LABEL = "Apple Inc."
_KEYWORD = "apple"  # used as a fuzzy-search fallback


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def identify_apple_entity() -> str:
    """Return the *exact* entity name for Apple Inc. stored in the DB.

    Robustness logic:
    1.   Try an exact (case-insensitive) match against the canonical label
         "Apple Inc.".  This covers the common / intended case.
    2.   If that fails, perform a keyword search for the word ``apple`` and
         choose the first match whose entity *type* is ``company``.  This
         protects us against schema/dataset variations or noisy data such as
         "Pineapple Holdings".
    3.   As a last resort, just return the first fuzzy match (if any) and let
         the calling code raise if subsequent data look-ups fail.
    """
    # 1️⃣  Exact-label attempt ------------------------------------------------
    for name in list_all_entities():
        if name.lower() == _CANONICAL_APPLE_LABEL.lower():
            return name

    # 2️⃣  Fuzzy keyword search ---------------------------------------------
    candidates = search_entities_by_keyword(_KEYWORD)
    for name in candidates:
        ent_type = get_entity_type(name)
        if ent_type and ent_type.lower() == "company":
            return name

    # 3️⃣  Fallback – take first fuzzy match (if any) ------------------------
    if candidates:
        return candidates[0]

    raise RuntimeError("Unable to locate Apple Inc. entity in the database.")


# ---------------------------------------------------------------------------
# Main execution path
# ---------------------------------------------------------------------------

def main(output_path: str):
    # Discover the correct label for Apple Inc. inside the augmented DB
    apple_name = identify_apple_entity()

    # Derive the ISO dates corresponding to the fiscal year-ends
    start_date = get_fiscal_year_end_date(START_YEAR)  # "2006-09-30"
    end_date = get_fiscal_year_end_date(END_YEAR)      # "2011-09-30"

    # Retrieve cumulative $100-basis values
    start_val = get_cumulative_basis_value(apple_name, start_date)
    end_val = get_cumulative_basis_value(apple_name, end_date)

    if start_val is None or end_val is None:
        raise ValueError(
            f"Missing cumulative value for {apple_name} on "
            f"{start_date if start_val is None else end_date}."
        )

    # Compute the 5-year cumulative percentage return
    cumulative_return_pct = calculate_percentage_return(start_val, end_val)

    answer = f"{cumulative_return_pct}%"  # expected: "395%"

    # Persist answer for the evaluation harness
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()
    main(args.output)