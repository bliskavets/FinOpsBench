import argparse
from typing import List

# Tools from the augmented toolbox
from tools_augmented import (
    list_reorg_categories_for_year,
    get_net_reorg_amount,
    compute_percentage_change,
)


KEY_TERMS = [
    "aircraft",
    "facility",
    "financing",
    "renegotiations",
    "rejections",
]

def _identify_target_category(candidates: List[str]) -> str:
    """Pick the category that simultaneously contains every keyword in
    *KEY_TERMS* (case-insensitive).  Raises if none / multiple are found.
    """
    matches = []
    for cat in candidates:
        lc = cat.lower()
        if all(term in lc for term in KEY_TERMS):
            matches.append(cat)
    if len(matches) == 0:
        raise ValueError("No matching category for aircraft & facility financing found.")
    if len(matches) > 1:
        raise ValueError(f"Ambiguous match – multiple categories fit: {matches}")
    return matches[0]


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage decrease for the aircraft & facility financing item (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1. Discover categories available for 2013 to obtain the exact DB label.
    cats_2013 = list_reorg_categories_for_year(2013)
    target_cat = _identify_target_category(cats_2013)

    # 2. Retrieve NET amounts for both years via the granular helper.
    net_2013 = get_net_reorg_amount(2013, target_cat)
    net_2012 = get_net_reorg_amount(2012, target_cat)

    # 3. Compute percentage change (2013 vs 2012).  Positive precision=1 to
    #    match formatting of expected answer (e.g. "-83.6%")
    answer = compute_percentage_change(net_2013, net_2012, precision=1)

    # 4. Persist.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
