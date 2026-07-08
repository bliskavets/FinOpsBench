import argparse

from tools_augmented import (
    list_single_year_labels_between,
    map_year_label_to_id,
    get_category_id,
    get_lease_obligation_amount,
    compute_range,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Determine which fiscal-year labels fall in the target window 2008-2012
    year_labels = list_single_year_labels_between(2008, 2012)

    # 2. Translate those labels into internal fiscal_year ids
    fiscal_year_ids = [map_year_label_to_id(lbl) for lbl in year_labels]

    # 3. Locate the lease category we care about – office space
    office_cat_id = get_category_id("office")

    # 4. Retrieve the "rent" obligation amount for each (year, category)
    rent_amounts = [
        get_lease_obligation_amount(fy_id, office_cat_id, "rent")
        for fy_id in fiscal_year_ids
    ]

    # 5. Compute the mathematical range (max − min)
    rng = compute_range(rent_amounts)

    # 6. Format identically to the expected answer – strip .0 if integer
    answer = str(int(rng)) if rng.is_integer() else f"{rng:.1f}"

    # 7. Persist the answer for the grader
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
