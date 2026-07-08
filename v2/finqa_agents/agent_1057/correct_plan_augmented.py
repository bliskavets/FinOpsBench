import argparse
from typing import List

from tools_augmented import (
    list_countries_by_continent,
    get_doors_for_country,
    get_total_worldwide_doors,
)


# ---------------------------------------------------------------------------
# Helper logic that breaks the problem into multiple tool-mediated steps.
# ---------------------------------------------------------------------------

def total_doors_for_continent(as_of_date: str, continent_keyword: str) -> int:
    """Return aggregated *doors* across every *primary* country that belongs
    to *continent_keyword* (case-insensitive).

    The function purposefully performs two separate tool calls so that an agent
    solving the task has to chain them:
        1. Discover the list of relevant countries for the continent via
           list_countries_by_continent().
        2. Fetch the individual door counts per country via
           get_doors_for_country() and aggregate them in Python.
    """

    # 1. Which countries count toward the continent total (Americas, Europe…)?
    countries: List[str] = list_countries_by_continent(continent_keyword, primary_only=True)

    # 2. Accumulate the door count country-by-country.
    total = 0
    for c in countries:
        total += get_doors_for_country(as_of_date, c)
    return total


def compute_europe_share(as_of_date: str = "2016-04-02") -> str:
    """Compute Europe’s share of worldwide wholesale doors as a percentage.

    The approach mirrors how a diligent analyst (or an agent) should proceed in
    the augmented environment: first sum up European countries only, then fetch
    the worldwide total (excluding distractor countries), and finally compute
    the share using standard rounding rules.
    """

    europe_total = total_doors_for_continent(as_of_date, "Europe")

    # Worldwide total that matches the company’s disclosure (distractor
    # countries excluded by default in the helper).
    worldwide_total = get_total_worldwide_doors(as_of_date, primary_only=True)

    percentage = round(europe_total / worldwide_total * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Correct plan (augmented) – compute door share.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    answer = compute_europe_share()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
