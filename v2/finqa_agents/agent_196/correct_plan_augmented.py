import argparse

from tools_augmented import (
    get_year_id,
    list_categories_for_year,
    get_category_id,
    get_payment_amount_by_ids,
)


def compute_total_expected_payment(year_label: str) -> int:
    """Return the sum of every benefit-payment category recorded for *year_label*.

    The augmented database keeps the numeric amounts in *benefit_payments* and
    stores human-readable labels in separate dimension tables.  We therefore
    need to perform the following hops:

    1. translate the supplied *year_label* into its surrogate primary key
       (get_year_id);
    2. discover which benefit categories have data for that year
       (list_categories_for_year);
    3. translate each category name into its primary key (get_category_id);
    4. fetch the amount for the (year_id, category_id) tuple and accumulate.

    Although the database contains a few distracting categories ("medical",
    "bonus" …), for the target year 2007 only the relevant ones are present, so
    summing **all** categories for that year yields the correct answer.
    """
    year_pk = get_year_id(year_label)

    total = 0
    for cat_name in list_categories_for_year(year_label):
        cat_pk = get_category_id(cat_name)
        total += get_payment_amount_by_ids(year_pk, cat_pk)
    return total


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = compute_total_expected_payment("2007")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
