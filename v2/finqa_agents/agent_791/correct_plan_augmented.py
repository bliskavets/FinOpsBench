import argparse

from tools_augmented import (
    search_accounting_items,
    get_item_balance,
    compute_percentage,
)


def _find_item_code(keyword: str) -> str:
    """Utility that locates the *first* accounting item whose *description* contains
    `keyword` (case-insensitive). Raises if nothing found.
    """
    matches = search_accounting_items(keyword)
    if not matches:
        raise ValueError(f"No accounting item found containing keyword '{keyword}'.")
    # Take the first match – deterministic because `search_accounting_items` sorts by code.
    return matches[0]["code"]


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Correct plan (augmented) – computes the share of interest & penalties "
            "within total unrecognized tax benefits as of 2007-12-31 by combining "
            "multiple higher-level tools."
        )
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – discover technical item codes via keyword search
    # ------------------------------------------------------------------
    total_unrec_code = _find_item_code("unrecognized tax benefits")
    interest_pen_code = _find_item_code("interest & penalties liability")

    # ------------------------------------------------------------------
    # Step 2 – fetch 2007-12-31 balances for both items
    # ------------------------------------------------------------------
    as_of = "2007-12-31"
    total_unrec = get_item_balance(total_unrec_code, as_of)
    interest_pen = get_item_balance(interest_pen_code, as_of)

    # ------------------------------------------------------------------
    # Step 3 – compute percentage (rounded to whole number, e.g. '18%')
    # ------------------------------------------------------------------
    answer = compute_percentage(interest_pen, total_unrec)

    # ------------------------------------------------------------------
    # Step 4 – persist result
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()