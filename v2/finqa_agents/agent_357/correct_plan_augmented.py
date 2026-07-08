import argparse
import os

# Import augmented tool layer
import tools_augmented as tools

"""
correct_plan_augmented.py
=========================
This script showcases **one** valid reasoning chain through the augmented
interface that leads to the answer of the question:

    "What was the change in the balance in millions of non-performing loans
     from 2012 to 2013?"

The augmented tool layer purposely fragments information so that an agent
needs several hops.  The plan below sticks to that philosophy:

    1. Discover the exact category name that contains the keyword
       "nonperform".  (filter_categories_by_keyword)
    2. Resolve this human-readable category into its internal `category_id`.
       (get_category_id)
    3. Transform the calendar years 2012 and 2013 to their `year_id`s.
       (get_year_id)
    4. Compute the absolute change between the two years using only IDs.
       (compute_absolute_change_by_ids)
    5. Present the integer answer and write it to `--output`.

The final answer should be the string "78" (millions).
"""


def main():
    parser = argparse.ArgumentParser(
        description="Compute change in non-performing loan balance (augmented DB)"
    )
    parser.add_argument(
        "--output", required=True, help="File where the answer will be written"
    )
    parser.add_argument(
        "--db_path",
        default="synthetic_finance.db",
        help="Path to the SQLite DB created by synthetic_db_generator_augmented.py",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 0) Make sure tool layer points at the correct database.
    # ------------------------------------------------------------------
    tools.set_db_path(args.db_path)

    # ------------------------------------------------------------------
    # 1) Discover the precise category name.
    # ------------------------------------------------------------------
    matching_categories = tools.filter_categories_by_keyword("nonperform")
    if not matching_categories:
        raise RuntimeError("Could not locate 'nonperforming' category via keyword filter")
    # In our dataset there is only one such match.
    category_name = matching_categories[0]

    # ------------------------------------------------------------------
    # 2) Resolve IDs for category and years.
    # ------------------------------------------------------------------
    cat_id = tools.get_category_id(category_name)
    year_id_2012 = tools.get_year_id(2012)
    year_id_2013 = tools.get_year_id(2013)

    # ------------------------------------------------------------------
    # 3) Compute absolute change using IDs.
    # ------------------------------------------------------------------
    change_mn = tools.compute_absolute_change_by_ids(cat_id, year_id_2012, year_id_2013)

    # Values are whole-million figures; convert to integer string.
    answer = str(int(change_mn))

    # ------------------------------------------------------------------
    # 4) Persist answer.
    # ------------------------------------------------------------------
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()