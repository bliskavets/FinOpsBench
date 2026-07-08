import argparse
from tools_augmented import (
    list_all_entities,
    search_entities,
    list_return_series,
    get_series_years,
    get_return_value,
)

"""
correct_plan_augmented.py
----------------------------------
Solves the question:
    "what was the difference in percentage 5 year cumulative total return
     between edwards lifesciences corporation and the s&p 500?"

The augmented DB is more granular than the base one, therefore the plan is:
1. Discover canonical entity names for both Edwards Lifesciences and S&P 500
   via the keyword‐search tool (no hard-coding apart from the search keyword).
2. Inspect the list of return series for one of the entities to obtain the
   exact series identifier that stores *5-year cumulative total return*.
3. Fetch the list of available years for that series for BOTH entities and
   locate the latest common year.
4. Retrieve the numeric return values for that common year for both entities.
5. Compute the absolute difference and round to nearest integer – as in the
   original task the numeric value is expressed as the return on an initial
   $100 investment, hence the number itself represents percentage points.
6. Write the answer as a percentage string (e.g. "88%").

All steps utilise ONLY the public tool interface declared in tools_augmented
– there is no direct SQL access or private helper usage here.
"""

SERIES_KEYWORD = "5y_cumulative_total_return"  # we will verify it exists via the tools


def resolve_single_entity(keyword: str) -> str:
    """Return a single canonical entity name matching *keyword* (case-insensitive)."""
    matches = search_entities(keyword)
    if not matches:
        raise ValueError(f"No entity found for keyword '{keyword}'.")
    # If multiple matches, try exact substring prioritisation, else first one.
    keyword_lower = keyword.lower()
    for m in matches:
        if keyword_lower in m.lower():
            return m
    # Fallback – first match
    return matches[0]


def pick_latest_common_year(entity_a: str, entity_b: str, series: str) -> int:
    years_a = set(get_series_years(entity_a, series))
    years_b = set(get_series_years(entity_b, series))
    common = sorted(years_a & years_b)
    if not common:
        raise ValueError("Entities have no common observation years.")
    return common[-1]  # latest year


def compute_difference(entity_a: str, entity_b: str, series: str, year: int) -> float:
    val_a = get_return_value(entity_a, series, year)
    val_b = get_return_value(entity_b, series, year)
    return val_a - val_b


def main(output_path: str):
    # 1) Resolve canonical names
    edwards = resolve_single_entity("edwards")
    sp500 = resolve_single_entity("s&p 500")  # this will ideally match the index itself

    # 2) Verify the desired series exists for Edwards (should also exist for S&P 500)
    series_list = list_return_series(edwards)
    if SERIES_KEYWORD not in series_list:
        raise RuntimeError("Expected return series not found in DB for Edwards.")

    # 3) Latest common year
    latest_year = pick_latest_common_year(edwards, sp500, SERIES_KEYWORD)

    # 4) Compute numeric difference
    diff = compute_difference(edwards, sp500, SERIES_KEYWORD, latest_year)
    diff_int = round(diff)  # 88.19 -> 88
    answer = f"{diff_int}%"

    # 5) Persist
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the correct answer using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    main(args.output)