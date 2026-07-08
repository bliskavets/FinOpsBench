import argparse

from tools import (
    list_property_categories,
    get_properties_count_for_category,
    get_total_properties_count,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to save answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Identify the exact category name for "outpatient medical".
    # ------------------------------------------------------------------
    # Rather than hard-coding the category label, we first fetch all
    # categories that exist in the database and locate the one that
    # includes the phrase "outpatient medical" (case-insensitive).
    # This makes the solution resilient to potential spelling / casing
    # variations.
    # ------------------------------------------------------------------
    categories = list_property_categories()
    outpatient_category = None
    for cat in categories:
        if "outpatient" in cat.lower() and "medical" in cat.lower():
            outpatient_category = cat
            break

    if outpatient_category is None:
        raise RuntimeError("Unable to locate 'outpatient medical' category in DB")

    # ------------------------------------------------------------------
    # Step-2: Retrieve counts for the selected category and for the total
    # portfolio.
    # ------------------------------------------------------------------
    outpatient_count = get_properties_count_for_category(outpatient_category)
    total_count = get_total_properties_count()

    if total_count == 0:
        raise ZeroDivisionError("Total property count is zero—cannot compute percentage")

    # ------------------------------------------------------------------
    # Step-3: Calculate the requested portion as a percentage with one
    # decimal place, matching the reporting format in the disclosure.
    # ------------------------------------------------------------------
    portion_pct = outpatient_count / total_count * 100.0
    answer = f"{portion_pct:.1f}%"

    # ------------------------------------------------------------------
    # Step-4: Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
