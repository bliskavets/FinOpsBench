import argparse

from tools_augmented import (
    list_available_fiscal_years,
    get_reserve_categories_for_year,
    get_reserve_amount,
    percentage,
)


def solve(target_year: int = 2008) -> str:
    """Derive the requested percentage for extensions/discoveries/additions
    as a share of the ending proved bitumen reserve balance for *target_year*.

    The logic is intentionally executed in multiple hops so that it mirrors the
    path an agent is expected to follow when the same tool-set is employed.
    """

    # --- Hop-1: confirm that the year we care about is available in the DB ---
    available_years = list_available_fiscal_years()
    if target_year not in available_years:
        raise ValueError(f"No reserve data stored for fiscal year {target_year}.")

    # --- Hop-2: enumerate all reserve change categories for that year ---
    categories = get_reserve_categories_for_year(target_year)

    # Sanity-check that the two categories we need are indeed present.
    required_cats = {"extensions_discoveries_additions", "end_of_year"}
    if not required_cats.issubset(set(categories)):
        missing = required_cats.difference(categories)
        raise RuntimeError(f"Missing categories in DB for {target_year}: {missing}")

    # --- Hop-3: retrieve the numeric amounts for numerator & denominator ---
    additions = get_reserve_amount(target_year, "extensions_discoveries_additions")
    ending_balance = get_reserve_amount(target_year, "end_of_year")

    # --- Hop-4: compute the desired percentage, formatted to one decimal ---
    return percentage(additions, ending_balance, decimals=1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
