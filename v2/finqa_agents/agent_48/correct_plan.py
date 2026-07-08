import argparse
from pathlib import Path

from tools import (
    list_available_categories,
    get_amounts_2013_2015,
    get_amounts_2016_2017,
)

def discover_target_category() -> str:
    """Heuristic discovery of the relevant obligation category.

    We purposely do *not* hard-code the exact category name to force a tiny
    amount of reasoning (string matching) that an agent will also have to do.
    The logic is simple yet demonstrates how the available discovery tool can
    be combined with lightweight Python processing.
    """
    candidates = list_available_categories()
    for cat in candidates:
        # The business question clearly calls for the category dealing with
        # "redeemable noncontrolling interests and call options with affiliates".
        # We therefore look for the keyword "redeemable" which uniquely
        # identifies the correct row in the synthetic DB created earlier.
        if "redeemable" in cat.lower():
            return cat
    raise ValueError("Could not locate the target obligation category in DB.")


def compute_range_for_category(category: str) -> float:
    """Collect yearly amounts (2013-2017) for *category* and return the range."""
    # Split retrieval into two hops on purpose (mirrors the tool design)
    part1 = get_amounts_2013_2015(category)  # years 2013-2015
    part2 = get_amounts_2016_2017(category)  # years 2016-2017

    all_years = part1 + part2  # five tuples (year, amount)
    if len(all_years) != 5:
        raise ValueError("Unexpected number of yearly observations; expected 5.")

    amounts = [amt for _year, amt in all_years]
    rng = max(amounts) - min(amounts)
    # The business convention in the scenario rounds to one decimal place.
    return round(rng, 1)


def main(output_path: Path):
    category = discover_target_category()
    rng = compute_range_for_category(category)

    with open(output_path, "w") as f:
        f.write(str(rng))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()
    main(Path(args.output))
