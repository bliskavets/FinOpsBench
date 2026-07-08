import argparse
from typing import List

from tools_augmented import (
    find_category_name_by_keyword,
    get_total_for_category,
    list_all_totals_for_type,
    calculate_percentage,
)


def derive_answer() -> str:
    """Derive the required percentage using the *augmented* toolset.

    Steps
    -----
    1. Locate the exact contractual-obligation category that contains the word
       "pension" (there is exactly one such category in the dataset).
    2. Retrieve its total dollar amount.
    3. Compute the aggregate contractual-obligations total by summing the
       *totals* of every contractual category (the augmented schema does **not**
       store a pre-computed grand total row on purpose).
    4. Convert (part / whole) into a percentage string rounded to the nearest
       integer.
    """
    # 1. Identify the target category programmatically (no hard-coding!)
    pension_category: str = find_category_name_by_keyword("pension", obligation_type="contractual")

    # 2. Fetch the numeric totals
    pension_total: float = get_total_for_category(pension_category)

    # 3. Compute the overall contractual-obligations total dynamically
    all_totals: List[float] = list_all_totals_for_type("contractual")
    overall_total: float = sum(all_totals)

    # 4. Calculate the percentage
    answer: str = calculate_percentage(pension_total, overall_total, round_to=0)
    return answer


def main(output_path: str):
    answer = derive_answer()
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()
    main(args.output)
