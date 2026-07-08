import argparse
from typing import Tuple

# Import the abstractions ("tools") that an agent would normally have to call
from tools import (
    list_available_entities,
    get_initial_cumulative_value,
    get_cumulative_value_on,
    calculate_absolute_return,
    compute_difference,
)


def _find_entity(candidate_keywords: Tuple[str, ...]) -> str:
    """Return the first entity whose name contains **all** keywords.

    Because entity names in the DB are lowercase, keywords are compared in
    lowercase as well.  This helper simply mimics how an agent could discover
    the exact canonical string for an entity when only fragments of the name
    are known (e.g. "UPS" → "united parcel service inc.").
    """
    entities = list_available_entities()
    for ent in entities:
        name_lc = ent.lower()
        if all(kw.lower() in name_lc for kw in candidate_keywords):
            return ent
    raise ValueError(f"No entity found that matches keywords {candidate_keywords}.")


def compute_answer() -> str:
    """Replicate, step-by-step, the calculations needed for the final answer."""
    # ---------------------------------------------------------------------
    # 1) Identify canonical entity names present in the DB -----------------
    # ---------------------------------------------------------------------
    ups_entity = _find_entity(("united", "parcel", "service"))
    sp500_entity = _find_entity(("standard", "poor", "500"))

    # ---------------------------------------------------------------------
    # 2) Obtain the initial (earliest) cumulative value for each entity ----
    # ---------------------------------------------------------------------
    # Each value should be $100.00 on 2011-12-31, but we do not hard-code it;
    # instead we query the DB to keep the logic generic.
    _init_date_ups, init_val_ups = get_initial_cumulative_value(ups_entity)
    _init_date_sp, init_val_sp = get_initial_cumulative_value(sp500_entity)

    # ---------------------------------------------------------------------
    # 3) Pull the final cumulative values for the comparison date ----------
    # ---------------------------------------------------------------------
    comparison_date = "2016-12-31"
    final_val_ups = get_cumulative_value_on(ups_entity, comparison_date)
    final_val_sp = get_cumulative_value_on(sp500_entity, comparison_date)

    # ---------------------------------------------------------------------
    # 4) Convert the dollar values to absolute returns ---------------------
    # ---------------------------------------------------------------------
    # Because the initial value is $100, the absolute return is numerically
    # equivalent to the % return (e.g. $189.72 – $100.00 = 89.72 → 89.72%).
    return_ups = calculate_absolute_return(init_val_ups, final_val_ups)
    return_sp = calculate_absolute_return(init_val_sp, final_val_sp)

    # ---------------------------------------------------------------------
    # 5) Compute the difference in percentage points ----------------------
    # ---------------------------------------------------------------------
    diff_pct_points = compute_difference(return_ups, return_sp)

    # ---------------------------------------------------------------------
    # 6) Format as a percentage string with two decimal places -------------
    # ---------------------------------------------------------------------
    answer_str = f"{diff_pct_points:.2f}%"
    return answer_str


def main():
    parser = argparse.ArgumentParser(
        description="Compute the required difference in cumulative shareholder return."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
