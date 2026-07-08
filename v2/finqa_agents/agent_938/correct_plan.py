import argparse
from decimal import Decimal, ROUND_HALF_UP

# Import ONLY the public tools exposed to the agent
from tools import (
    list_cost_categories,
    get_category_id,
    list_years_for_category,
    get_cost_by_category_id,
)


###########################################################################
# Helper (internal) utility functions – these are *not* exposed as tools. #
###########################################################################

def _select_target_category(candidate_keywords=("net", "capitalized", "cost")) -> str:
    """Pick the category whose name contains *all* of the keywords.

    We intentionally go through *all* categories (1-st hop) so that the
    pipeline is forced to perform some reasoning instead of hard-coding the
    string literal "net capitalized costs".
    """
    keywords = [kw.lower() for kw in candidate_keywords]
    for name in list_cost_categories():  # tool call #1
        lowered = name.lower()
        if all(kw in lowered for kw in keywords):
            return name
    raise RuntimeError("Could not find a category matching the expected keywords.")


def _compute_percentage_increase(new_val: int, old_val: int) -> str:
    """Return percentage difference, rounded half-up to two decimals as a string."""
    pct = (Decimal(new_val) - Decimal(old_val)) / Decimal(old_val) * Decimal(100)
    pct = pct.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{pct}%"


#######################
#      MAIN PLAN      #
#######################

def main(output_path: str):
    # 1) Locate the proper cost category (uses list_cost_categories)
    category_name = _select_target_category()

    # 2) Retrieve its internal identifier (2-nd hop)
    cat_id = get_category_id(category_name)
    if cat_id is None:
        raise RuntimeError("Internal error – category disappeared between calls.")

    # 3) Sanity-check that both required years are present (3-rd hop)
    years_available = list_years_for_category(cat_id)
    required_years = {2017, 2018}
    if not required_years.issubset(years_available):
        raise RuntimeError("Database does not contain both 2017 and 2018 figures.")

    # 4) Obtain the amounts for each year (two separate tool calls – 4-th & 5-th hops)
    value_2017 = get_cost_by_category_id(cat_id, 2017)
    value_2018 = get_cost_by_category_id(cat_id, 2018)
    if value_2017 is None or value_2018 is None:
        raise RuntimeError("Could not retrieve cost values for the needed years.")

    # 5) Compute the answer (pure Python logic)
    answer = _compute_percentage_increase(value_2018, value_2017)

    # 6) Persist to disk
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan that uses the provided tools to compute the requested percentage increase.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()
    main(args.output)
