import argparse
from tools_augmented import (
    list_debt_categories,
    get_periods_for_year_range,
    fetch_debt_amount,
    get_special_period_label_after_year,
    sum_numbers,
    subtract,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File where the final answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the exact debt-category name for joint-venture debt.
    # ------------------------------------------------------------------
    #    We purposely *discover* the correct label at runtime via the helper
    #    instead of hard-coding it so that the script continues to work even
    #    if the database schema is changed in the future.
    # ------------------------------------------------------------------
    possible_categories = list_debt_categories()
    joint_venture_label = None
    for name in possible_categories:
        if name.lower().strip() == "joint venture debt":
            joint_venture_label = name  # preserve original casing from DB
            break
    if joint_venture_label is None:
        raise RuntimeError("Could not locate the joint-venture debt category.")

    # ------------------------------------------------------------------
    # 2. Discover the period labels that correspond to 2012-2016 inclusive.
    # ------------------------------------------------------------------
    five_year_labels = get_periods_for_year_range(2012, 2016)

    # ------------------------------------------------------------------
    # 3. Fetch the debt figures for each of those five year-specific labels.
    # ------------------------------------------------------------------
    five_year_amounts = [
        fetch_debt_amount(joint_venture_label, lbl) for lbl in five_year_labels
    ]

    # 4. Sum the five individual amounts.
    total_2012_to_2016 = sum_numbers(five_year_amounts)

    # ------------------------------------------------------------------
    # 5. Identify the special open-ended period *after* 2016.
    # ------------------------------------------------------------------
    thereafter_label = get_special_period_label_after_year(2016)

    # 6. Fetch the joint-venture debt amount for that open-ended period.
    amount_after_2016 = fetch_debt_amount(joint_venture_label, thereafter_label)

    # ------------------------------------------------------------------
    # 7. Compute the required difference and persist the answer.
    # ------------------------------------------------------------------
    difference = subtract(total_2012_to_2016, amount_after_2016)

    with open(args.output, "w") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()
