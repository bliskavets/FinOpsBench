import argparse
from pathlib import Path
from collections import defaultdict

from tools_augmented import (
    list_available_categories,
    list_subsidiaries_for_category,
    get_amounts_2013_2015,
    get_amounts_2016_2017,
)

def discover_target_category() -> str:
    """Locate the obligation category that corresponds to the question.

    We search for the keyword "redeemable" (case-insensitive) because it
    uniquely appears in the target row description taken from the original
    narrative.
    """
    for cat in list_available_categories():
        if "redeemable" in cat.lower():
            return cat
    raise ValueError("Target category not found in DB – check data generation.")


def collect_yearly_totals(category: str) -> dict:
    """Return a mapping {year: total_amount_across_subsidiaries}."""
    totals = defaultdict(float)  # year -> aggregated amount

    subsidiaries = list_subsidiaries_for_category(category)
    if not subsidiaries:
        raise ValueError(f"No subsidiaries reported amounts for category '{category}'.")

    # Gather amounts per subsidiary and aggregate per year
    for sub in subsidiaries:
        part1 = get_amounts_2013_2015(category, sub)
        part2 = get_amounts_2016_2017(category, sub)
        for year, amt in part1 + part2:
            totals[year] += amt

    # Ensure we have all 5 target years
    expected_years = {2013, 2014, 2015, 2016, 2017}
    if set(totals.keys()) != expected_years:
        missing = expected_years - set(totals.keys())
        raise ValueError(f"Missing data for years: {sorted(missing)}")

    return totals


def compute_range(yearly_totals: dict) -> float:
    amounts = list(yearly_totals.values())
    rng = max(amounts) - min(amounts)
    return round(rng, 1)


def main(output_path: Path):
    category = discover_target_category()
    yearly_totals = collect_yearly_totals(category)
    answer = compute_range(yearly_totals)

    with open(output_path, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to save the computed answer")
    args = parser.parse_args()
    main(Path(args.output))
