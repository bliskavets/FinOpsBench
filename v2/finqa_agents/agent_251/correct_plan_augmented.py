import argparse

from tools_augmented import (
    get_year_id,
    get_category_id,
    get_excluded_shares_million,
    compute_absolute_difference,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Multi-hop retrieval of the two relevant numeric values
    # ------------------------------------------------------------------
    restricted_cat_id = get_category_id("Restricted")
    if restricted_cat_id is None:
        raise RuntimeError("Could not locate the 'Restricted' share category in the DB.")

    # Step 1: translate calendar years → surrogate ids used in the DB
    year_2016_id = get_year_id(2016)
    year_2015_id = get_year_id(2015)
    if year_2016_id is None or year_2015_id is None:
        raise RuntimeError("Missing fiscal year ids for 2015 or 2016 in the DB.")

    # Step 2: look up excluded shares (in millions) for each year
    shares_2016 = get_excluded_shares_million(year_2016_id, restricted_cat_id)
    shares_2015 = get_excluded_shares_million(year_2015_id, restricted_cat_id)

    if shares_2016 is None or shares_2015 is None:
        raise RuntimeError("Failed to retrieve excluded share counts for the relevant years.")

    # Step 3: compute the absolute variation
    variation = compute_absolute_difference(shares_2016, shares_2015)

    # Persist answer as plain string so the grader can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(variation))


if __name__ == "__main__":
    main()