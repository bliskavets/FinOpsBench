import argparse
from tools_augmented import (
    list_all_units,
    find_unit_id,
    get_percentage_by_unit_id,
    compute_ratio,
)


# ---------------------------------------------------------------------------
# High-level reasoning steps for the augmented environment
# ---------------------------------------------------------------------------
# 1. Verify that the strategic-merchandise units we care about ("grocery" and
#    "health and wellness") actually exist in the DB.  We use the helper
#    `list_all_units()` so the plan fails loudly if the schema/data change.
# 2. Translate these human-readable names into the internal `unit_id`s through
#    `find_unit_id()`.
# 3. Fetch the 2018 net-sales percentage for each unit with
#    `get_percentage_by_unit_id()`.
# 4. Calculate the desired ratio via `compute_ratio()`.
# 5. Round to one decimal place because the evaluation set expects the answer
#    formatted that way ("5.1").
# ---------------------------------------------------------------------------


TARGET_FY = 2018
GROCERY_UNIT_NAME = "grocery"
HEALTH_UNIT_NAME = "health and wellness"


def derive_ratio_2018() -> float:
    """Return the grocery-to-health ratio for fiscal year 2018 as float."""
    # Step 1 – data sanity-check ------------------------------------------------
    available_units = {name.lower() for name in list_all_units()}
    required = {GROCERY_UNIT_NAME, HEALTH_UNIT_NAME}
    if not required.issubset(available_units):
        raise RuntimeError(
            f"Database missing required units: {required - available_units}"
        )

    # Step 2 – resolve unit IDs -------------------------------------------------
    grocery_id = find_unit_id(GROCERY_UNIT_NAME)
    health_id = find_unit_id(HEALTH_UNIT_NAME)

    # Step 3 – obtain 2018 percentages -----------------------------------------
    grocery_pct = get_percentage_by_unit_id(grocery_id, TARGET_FY)
    health_pct = get_percentage_by_unit_id(health_id, TARGET_FY)

    # Step 4 – compute ratio ----------------------------------------------------
    return compute_ratio(grocery_pct, health_pct)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File path where the answer string will be written"
    )
    args = parser.parse_args()

    ratio = derive_ratio_2018()
    answer_str = f"{round(ratio, 1)}"  # one-decimal precision

    with open(args.output, "w") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()