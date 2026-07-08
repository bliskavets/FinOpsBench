import argparse
from tools import list_entities, get_available_years_for_entity, get_cumulative_return

"""
correct_plan.py

Uses the abstractions exposed in tools.py to compute the answer to the
question:
    "what was the difference in percentage 5 year cumulative total return
     between edwards lifesciences corporation and the s&p 500?"

Strategy (all via public tools):
1. Discover all entities present in the DB.
2. Identify the entity that corresponds to Edwards Lifesciences (case‐
   insensitive substring search for the word "edwards").
3. Identify the entity that corresponds exactly to "S&P 500".
4. For both entities, fetch the list of available years and take the most
   recent one (the dataset spans 2010-2014, so that will be 2014).
5. Retrieve the cumulative total return values for that year for both
   entities.
6. Compute the absolute difference and round it to the nearest integer – the
   scenario expresses returns as dollar value relative to an initial $100
   investment, so the numerical difference is the percentage point spread.
7. Produce the result as a percentage string (e.g. "88%").

The entire computation happens through the sanctioned tool interface – there
is no direct SQL access here.
"""

def find_entity_by_keyword(keyword: str):
    """Return the first entity name that contains the keyword (case-insensitive)."""
    keyword_lower = keyword.lower()
    for ent in list_entities():
        if keyword_lower in ent.lower():
            return ent
    raise ValueError(f"No entity containing '{keyword}' found in DB.")


def main(output_path: str):
    # 1. Resolve entity names via discovery tools
    edwards_entity = find_entity_by_keyword("edwards")
    sp500_entity = "S&P 500"  # exact match expected; present in DB

    # 2. Determine the common most-recent year of data (should be 2014)
    edw_years = get_available_years_for_entity(edwards_entity)
    sp_years = get_available_years_for_entity(sp500_entity)
    common_year = min(max(edw_years), max(sp_years))  # ensure year exists for both

    # 3. Fetch cumulative returns
    edw_return = get_cumulative_return(edwards_entity, common_year)
    sp_return = get_cumulative_return(sp500_entity, common_year)

    # 4. Compute the percentage-point difference and format
    diff = edw_return - sp_return
    diff_int = round(diff)  # 88.19 -> 88
    answer = f"{diff_int}%"

    # 5. Persist answer
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the correct answer using provided tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    main(args.output)