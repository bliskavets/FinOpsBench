import argparse
from pathlib import Path

# Import the higher-level abstractions that sit on top of the *augmented* DB
from tools_augmented import (
    get_country_code,
    list_pension_plans,
    get_obligation_amount,
    compute_difference,
)


def _locate_german_plan() -> str:
    """Return the (single) pension-plan name that belongs to Germany.

    The augmented database may contain several German plans in the future. For
    robustness we pick the first plan whose name contains the word "german".
    """
    de_code = get_country_code("Germany")          # → "DE"
    plans   = list_pension_plans(de_code)           # e.g. ["German Pension Plan"]

    # Prefer an explicit match containing the substring "german" (case-insensitive)
    for name in plans:
        if "german" in name.lower():
            return name

    # Fallback: if no such substring exists, just take the first entry.
    if not plans:
        raise ValueError("No pension plans found for Germany in the DB.")
    return plans[0]


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2015 difference (in USD millions) between the accumulated "
                    "and projected benefit obligations for the German pension plan."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step 1 – identify the relevant pension plan for Germany
    # ---------------------------------------------------------------------
    german_plan_name = _locate_german_plan()

    # ---------------------------------------------------------------------
    # Step 2 – retrieve the 2015 figures for that plan (ABO & PBO)
    # ---------------------------------------------------------------------
    abo_2015 = get_obligation_amount(german_plan_name, "ABO", 2015)
    pbo_2015 = get_obligation_amount(german_plan_name, "PBO", 2015)

    # ---------------------------------------------------------------------
    # Step 3 – compute the requested difference (ABO minus PBO)
    # ---------------------------------------------------------------------
    difference = compute_difference(abo_2015, pbo_2015)

    # ---------------------------------------------------------------------
    # Step 4 – persist the result for the evaluation harness
    # ---------------------------------------------------------------------
    Path(args.output).write_text(str(int(difference)))


if __name__ == "__main__":
    main()
