import argparse

from tools_augmented import (
    get_company_total_capacity,
    get_total_capacity_for_parent,
)


PARENT_NAME = "entergy corporation"
SUBSIDIARY_NAME = "entergy arkansas"


def compute_entergy_arkansas_portion_augmented() -> str:
    """Compute what portion (percentage) of Entergy Corporation's total
    dependable generation capacity is owned/leased by Entergy Arkansas.

    Returns
    -------
    str
        Percentage formatted with one decimal place and a percent sign,
        e.g. "22.6%".
    """
    # 1) Total capacity for the whole Entergy Corporation portfolio.
    total_parent_capacity = get_total_capacity_for_parent(PARENT_NAME)

    # 2) Individual capacity for Entergy Arkansas.
    arkansas_capacity = get_company_total_capacity(SUBSIDIARY_NAME)

    # 3) Compute share and format.
    if total_parent_capacity == 0:
        raise ZeroDivisionError("Parent company has zero total capacity – cannot compute proportion.")

    share_pct = arkansas_capacity / total_parent_capacity * 100
    return f"{share_pct:.1f}%"


def main(output_path: str):
    answer = compute_entergy_arkansas_portion_augmented()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=(
            "Compute the share of total properties operated by Entergy Corporation that "
            "are used by Entergy Arkansas using the augmented toolset."
        )
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the computed answer will be written.",
    )
    args = parser.parse_args()

    main(args.output)
