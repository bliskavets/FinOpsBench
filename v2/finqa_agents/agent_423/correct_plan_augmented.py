import argparse
from tools_augmented import (
    list_all_metric_aliases,
    get_metric_id_from_alias,
    list_years_for_metric,
    get_metric_amount,
    calculate_percentage_change,
)


TARGET_KEYWORDS = {
    "intrinsic",
    "value",
    "stock",
    "options",
    "exercised",
}


def pick_relevant_alias(aliases):
    """Return the alias that seems to describe the intrinsic value of options exercised.

    Strategy: choose the *first* alias that contains all TARGET_KEYWORDS
    (case‐insensitive word match).  The database was constructed such that at
    least one alias fulfils this criterion.
    """
    for alias in aliases:
        words = set(alias.lower().split())
        if TARGET_KEYWORDS.issubset(words):
            return alias
    raise RuntimeError("Could not locate the required metric alias in the database.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in intrinsic value of stock options exercised from 2009 to 2010 using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – Discover metric aliases and identify the relevant metric
    # ------------------------------------------------------------------
    aliases = list_all_metric_aliases()
    intrinsic_alias = pick_relevant_alias(aliases)

    # ------------------------------------------------------------------
    # STEP 2 – Resolve the alias to an internal metric_id
    # ------------------------------------------------------------------
    metric_id = get_metric_id_from_alias(intrinsic_alias)
    if metric_id is None:
        raise RuntimeError("Failed to resolve metric alias to metric_id – database inconsistency.")

    # ------------------------------------------------------------------
    # STEP 3 – Enumerate available years and ensure 2009 & 2010 exist
    # ------------------------------------------------------------------
    years = list_years_for_metric(metric_id)
    if not {2009, 2010}.issubset(years):
        raise RuntimeError("Database missing required years for the intrinsic value metric.")

    # ------------------------------------------------------------------
    # STEP 4 – Retrieve the intrinsic values for 2009 and 2010
    # ------------------------------------------------------------------
    value_2009 = get_metric_amount(metric_id, 2009)
    value_2010 = get_metric_amount(metric_id, 2010)

    # ------------------------------------------------------------------
    # STEP 5 – Calculate percentage change (2009 ➔ 2010)
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(value_2010, value_2009)

    answer = f"{pct_change}%"

    # ------------------------------------------------------------------
    # STEP 6 – Persist answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
