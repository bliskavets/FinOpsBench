import sys
from argparse import ArgumentParser, Namespace
from typing import Dict

# Import TOOL functions that were created in tools.py
from tools import (
    list_contractual_categories,
    get_total_value_for_category,
)

LONG_TERM_ROW_NAME = "long-term debt"
TOTAL_OBLIGATIONS_ROW_NAME = "total contractual obligations"


def _lookup_category_ids() -> Dict[str, int]:
    """Return a mapping from *lower-cased* category name to its primary-key id."""
    mapping: Dict[str, int] = {}
    for row in list_contractual_categories():
        name = row["category"].lower()
        mapping[name] = row["id"]
    return mapping


def compute_ratio() -> float:
    """Compute ratio of long-term debt total to total contractual obligations."""
    name_to_id = _lookup_category_ids()

    if LONG_TERM_ROW_NAME not in name_to_id:
        raise KeyError(f"Category '{LONG_TERM_ROW_NAME}' not present in DB.")
    if TOTAL_OBLIGATIONS_ROW_NAME not in name_to_id:
        raise KeyError(f"Category '{TOTAL_OBLIGATIONS_ROW_NAME}' not present in DB.")

    long_term_id = name_to_id[LONG_TERM_ROW_NAME]
    total_obl_id = name_to_id[TOTAL_OBLIGATIONS_ROW_NAME]

    long_term_total = get_total_value_for_category(long_term_id)
    overall_total = get_total_value_for_category(total_obl_id)

    if overall_total == 0:
        raise ZeroDivisionError("Total contractual obligations is zero.")

    return long_term_total / overall_total


def main(args: Namespace):
    ratio = compute_ratio()
    ratio_rounded = round(ratio, 2)  # two-decimal precision as in the expected answer

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(f"{ratio_rounded:.2f}")


if __name__ == "__main__":
    parser = ArgumentParser(description="Compute the ratio of long-term debt to total contractual obligations using tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    cli_args = parser.parse_args()
    main(cli_args)
