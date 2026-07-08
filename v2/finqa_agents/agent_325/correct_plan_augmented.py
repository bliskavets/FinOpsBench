import argparse

from tools_augmented import (
    get_effect_type_id,
    get_year_id,
    get_effect_value_by_ids,
    compute_percentage_change,
)


EFFECT_CODE = "effects_foreign_ops_tax_credits"
METRIC = "annual"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change of the foreign operations tax effect between 2004 and 2006 using the augmented toolset.")
    parser.add_argument("--output", required=True, help="File path where the final answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Translate human-readable keys (effect code & calendar year)
    #         into their internal surrogate IDs present in the DB.
    # ------------------------------------------------------------------
    effect_type_id = get_effect_type_id(EFFECT_CODE)
    year_id_2004 = get_year_id(2004)
    year_id_2006 = get_year_id(2006)

    # ------------------------------------------------------------------
    # Step 2: Retrieve the annual metric values for both years.
    # ------------------------------------------------------------------
    value_2004 = get_effect_value_by_ids(effect_type_id, year_id_2004, METRIC)
    value_2006 = get_effect_value_by_ids(effect_type_id, year_id_2006, METRIC)

    # ------------------------------------------------------------------
    # Step 3: Compute the percentage increase.
    # ------------------------------------------------------------------
    pct_increase = compute_percentage_change(value_2006, value_2004)

    # ------------------------------------------------------------------
    # Step 4: Format answer as an integer percentage string.
    # ------------------------------------------------------------------
    if pct_increase.is_integer():
        answer = f"{int(pct_increase)}%"
    else:
        answer = f"{pct_increase:.2f}%"

    # ------------------------------------------------------------------
    # Step 5: Persist answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
