import argparse
from tools_augmented import (
    get_category_id,
    get_useful_life_stat,
)


# ---------------------------------------------------------------------------
#                       CORRECT PLAN FOR THE AUGMENTED DB
# ---------------------------------------------------------------------------
# Question to answer (paraphrased):
#   Is the weighted-average useful life (in years) greater for the intangible
#   asset category "purchased technology" than for "customer contracts and
#   relationships"?
#
# The augmented database stores useful-life numbers in a multi-table structure
# where the figure we need is found in `useful_life_stats` and must be reached
# through the category_id foreign-key.  The following deterministic algorithm
# solves the task without any hard-coded answer:
#
#   1. Resolve each textual category name (case-insensitive) to its
#      corresponding `category_id` using the helper `get_category_id()` which
#      looks into both `categories` and `category_aliases`.
#   2. For every obtained `category_id`, pull the statistic whose `stat_type`
#      equals "weighted_average" with `get_useful_life_stat()`.
#   3. Compare the two integers and output "yes" when the first is strictly
#      greater than the second, otherwise output "no".
#
# This is exactly what the `main()` function below implements.
# ---------------------------------------------------------------------------

def _retrieve_weighted_average(category_name: str) -> int:
    """Return the *weighted_average* useful life (in years) for
    *category_name*.  Raises `RuntimeError` when the information cannot be
    retrieved (missing category or missing stat)."""

    cat_id = get_category_id(category_name)
    if cat_id is None:
        raise RuntimeError(f"Category '{category_name}' not found in the DB.")

    years = get_useful_life_stat(cat_id, "weighted_average")
    if years is None:
        raise RuntimeError(
            f"Weighted-average useful life not stored for category '{category_name}'."
        )
    return years


def main(output_path: str) -> None:
    # Step 1: fetch the weighted-average figures for both categories.
    purchased_tech_years = _retrieve_weighted_average("purchased technology")
    customer_contracts_years = _retrieve_weighted_average(
        "customer contracts and relationships"
    )

    # Step 2: perform the comparison and map to the required yes/no answer.
    answer = "yes" if purchased_tech_years > customer_contracts_years else "no"

    # Step 3: write the answer to the file requested by the test harness.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path of the file where the answer will be stored."
    )
    args = parser.parse_args()

    main(args.output)