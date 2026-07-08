import argparse
import os
from tools_augmented import (
    list_obligation_types,
    get_obligation_id_by_name,
    get_obligation_amount_by_id,
    compute_total_of_included_obligations,
)

"""
correct_plan_augmented.py
-------------------------
Deterministic (non-agentic) solution that answers the question:
    "What percentage of total aggregate contractual obligations is composed of
    long-term debt?"

The script demonstrates a *multi-hop* usage pattern over the augmented tool
interface:
    1. Ask for the obligation categories that are counted in the grand total.
    2. Locate the entry whose (case-insensitive) name is "long-term debt".
    3. Resolve this human-readable name to the internal *item_id*.
    4. Retrieve the aggregate amount (in millions) for that *item_id*.
    5. Independently compute the grand total by summing all obligations that
       have `include_in_total = 1` via the dedicated helper tool.
    6. Calculate the percentage, round to the nearest whole number, append the
       percent sign and persist the answer to the path provided via `--output`.

At no point are numeric constants hard-coded; every figure is obtained through
`tools_augmented.py`.
"""


def compute_long_term_debt_percentage() -> str:
    # 1) Obtain the universe of relevant obligations (those included in the total)
    included_items = list_obligation_types(only_in_total=True)

    # 2) Locate the canonical spelling for long-term debt
    ltd_name = None
    for name in included_items:
        if name.lower() == "long-term debt":
            ltd_name = name  # preserve DB spelling
            break
    if ltd_name is None:
        raise RuntimeError("'long-term debt' not found among included obligations")

    # 3) Resolve to DB primary key and fetch dollar amount
    ltd_id = get_obligation_id_by_name(ltd_name)
    ltd_amount = get_obligation_amount_by_id(ltd_id)

    # 4) Compute the grand total dynamically (ignores the pre-published summary row)
    grand_total = compute_total_of_included_obligations()

    # 5) Percentage calculation
    pct_int = round(ltd_amount / grand_total * 100)
    return f"{pct_int}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file that will receive the answer")
    args = parser.parse_args()

    answer = compute_long_term_debt_percentage()

    # Ensure destination directory exists (arg may be just a filename).
    dest_dir = os.path.dirname(args.output)
    if dest_dir:
        os.makedirs(dest_dir, exist_ok=True)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
