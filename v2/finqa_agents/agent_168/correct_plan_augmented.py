import argparse

from tools_augmented import (
    list_available_categories,
    get_amount_for_year_category,
    compute_ratio,
)


def main():
    """Compute the ratio of direct premiums to ceded premiums for 2008 using
    only the public tool interface provided in tools_augmented.py.
    """
    parser = argparse.ArgumentParser(description="Compute 2008 direct-to-ceded ratio")
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1. Discover which categories are available for 2008.
    # ------------------------------------------------------------------
    categories_2008 = [c.lower() for c in list_available_categories(2008)]

    # The canonical names we expect to find.  We perform a small safety check
    # in case the DB contains unexpected capitalisation or whitespace.
    if "direct" not in categories_2008 or "ceded" not in categories_2008:
        raise RuntimeError("Required categories ('direct', 'ceded') not found for 2008.")

    # ------------------------------------------------------------------
    # Step 2. Fetch the annual amounts for those two categories.
    # ------------------------------------------------------------------
    direct_amt = get_amount_for_year_category(2008, "direct")
    ceded_amt = get_amount_for_year_category(2008, "ceded")

    # ------------------------------------------------------------------
    # Step 3. Compute the desired ratio with two-decimal precision.
    # ------------------------------------------------------------------
    ratio = compute_ratio(direct_amt, ceded_amt, precision=2)

    # ------------------------------------------------------------------
    # Step 4. Persist result.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(str(ratio))


if __name__ == "__main__":
    main()
