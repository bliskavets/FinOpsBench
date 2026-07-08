import sys
from pathlib import Path

from tools_augmented import (
    list_categories_by_classification,
    get_yearly_balance,
    compute_percentage_change,
)


def _locate_held_for_investment() -> str:
    """Return the canonical category name for *held for investment*.

    We purposefully search through the *lending commitments* bucket so that the
    reasoning chain involves at least one extra hop (discovering categories
    first, then selecting the relevant one).
    """

    # 1) Enumerate all categories under the "lending commitments" umbrella.
    lending_categories = list_categories_by_classification("lending commitments")

    # 2) Find the one that corresponds to the required category.
    for cat in lending_categories:
        if cat.lower() == "held for investment":
            return cat  # return the DB's exact canonical spelling

    # Should never happen if the DB generator is correct.
    raise RuntimeError("'held for investment' category not found in DB – data generation bug.")


def main() -> None:  # noqa: D401
    """Compute the YoY growth rate for held-for-investment lending commitments
    (2017 ➞ 2018) and persist it to the file supplied via --output.
    """

    # ------------------------------------------------------------------
    # 0. Parse CLI args – we expect a mandatory `--output <path>` flag.
    # ------------------------------------------------------------------
    try:
        out_idx = sys.argv.index("--output") + 1
        output_path = Path(sys.argv[out_idx])
    except (ValueError, IndexError):
        print("Error: --output argument is required", file=sys.stderr)
        sys.exit(1)

    # ------------------------------------------------------------------
    # 1. Discover the canonical name for the target category.
    # ------------------------------------------------------------------
    category_name = _locate_held_for_investment()

    # ------------------------------------------------------------------
    # 2. Retrieve the 2018 and 2017 balances (in USD millions).
    # ------------------------------------------------------------------
    amount_2018 = get_yearly_balance(category_name, 2018)
    amount_2017 = get_yearly_balance(category_name, 2017)

    # ------------------------------------------------------------------
    # 3. Compute the YoY growth rate and format it with one decimal place.
    # ------------------------------------------------------------------
    answer = compute_percentage_change(current_amount=amount_2018, previous_amount=amount_2017)

    # ------------------------------------------------------------------
    # 4. Persist the answer so the grader can compare it against ground-truth.
    # ------------------------------------------------------------------
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()