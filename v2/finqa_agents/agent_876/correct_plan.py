import argparse, os
from tools import (
    list_obligation_categories,
    get_total_amount_for_obligation,
    get_grand_total_contractual_obligations,
)

"""
correct_plan.py
---------------
This script contains a **deterministic, non-agentic** solution that answers the
question:
    "What percentage of total aggregate contractual obligations is composed of
    long-term debt?"

The script purposefully employs the public tools exposed in *tools.py* to
mirror the sort of multi-hop reasoning an LLM agent will need to replicate.
The logic is straightforward:
    1. Ask for the list of contractual-obligation categories.
    2. Identify the category whose name is (case-insensitive) "long-term debt".
    3. Retrieve that category’s total amount via the dedicated tool.
    4. Retrieve the grand total of all contractual obligations.
    5. Compute the percentage and round to the nearest whole number.
    6. Write the answer as a string such as "73%" to the required output file.

Note that **the script never hard-codes any numeric constant**; all data are
obtained via the curated tool interface that sits on top of the SQLite
synthetic database.
"""


def compute_long_term_debt_share() -> str:
    # 1) Discover available categories
    categories = list_obligation_categories()

    # 2) Find the exact spelling for long-term debt (case insensitive)
    ltd_key = None
    for name in categories:
        if name.lower() == "long-term debt":
            ltd_key = name  # preserve original spelling just in case
            break
    if ltd_key is None:
        raise ValueError("'long-term debt' category not found in obligations list")

    # 3) Pull numeric amounts using the abstraction tools
    long_term_debt_amount = get_total_amount_for_obligation(ltd_key)
    grand_total = get_grand_total_contractual_obligations()

    # 4) Compute percentage and round to the nearest integer
    pct_int = round(long_term_debt_amount / grand_total * 100)
    return f"{pct_int}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    answer = compute_long_term_debt_share()

    # Ensure target directory exists
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()