import argparse
from typing import List

from tools_augmented import (
    find_obligation_ids_by_keyword,
    get_opening_balance_for_year,
    compute_arithmetic_mean,
)


KEYWORD = "asset retirement"  # what we search for within obligation descriptions
YEARS = (2003, 2002)  # years of interest, intentionally unsorted to show generic logic


def _select_relevant_obligation_id(candidates: List[int]) -> int:
    """Select an obligation_id from *candidates* that has balances recorded for
    *all* YEARS of interest.  Raises if none satisfy the requirement."""
    for obl_id in candidates:
        if all(get_opening_balance_for_year(obl_id, yr) is not None for yr in YEARS):
            return obl_id
    raise RuntimeError("No obligation_id has opening balances for all required years.")


def _format_answer(value: float) -> str:
    """Return the concise textual representation of *value* matching ground-truth."""
    if value == int(value):
        return str(int(value))
    # Strip superfluous trailing zeros (e.g. 327.500000 → 327.5)
    text = f"{value:.10f}"  # plenty of precision
    text = text.rstrip("0").rstrip(".")
    return text


def main():
    parser = argparse.ArgumentParser(
        description="Compute average ARO opening balance (Jan-1) for 2002 & 2003 using augmented tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    # 1. Identify obligation_id(s) whose description mentions our key phrase.
    candidate_ids = find_obligation_ids_by_keyword(KEYWORD)
    if not candidate_ids:
        raise RuntimeError("Could not locate any obligation account related to asset retirement.")

    # 2. From candidates pick one that actually has data for the years needed.
    obligation_id = _select_relevant_obligation_id(candidate_ids)

    # 3. Retrieve January-1 balances for 2002 and 2003.
    balance_2003 = get_opening_balance_for_year(obligation_id, 2003)
    balance_2002 = get_opening_balance_for_year(obligation_id, 2002)

    if balance_2003 is None or balance_2002 is None:
        raise RuntimeError("Missing opening balance data for one of the required years.")

    # 4. Compute average.
    average_balance = compute_arithmetic_mean(balance_2003, balance_2002)

    # 5. Persist answer.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(_format_answer(average_balance))


if __name__ == "__main__":
    main()
