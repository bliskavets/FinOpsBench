import argparse

# Import the high-level abstractions ("tools") that were exposed for the agent.
from tools import (
    list_all_obligation_categories,
    get_total_obligations,
    get_less_than_one_year_due,
    calculate_percentage,
)


def main():
    """Execute the deterministic plan that arrives at the correct answer.

    Steps performed:
    1. Discover which obligation categories exist using the helper tool.
    2. Select the category that matches the wording in the question
       ("Property & Casualty").
    3. Retrieve both the total contractual obligations and the amount due
       in <1 year for that category via dedicated tools.
    4. Feed those two numbers into the generic percentage-formatting tool.
    5. Persist the result to the provided output path.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Determine the exact category label available inside the dataset
    # ------------------------------------------------------------------
    available_categories = list_all_obligation_categories()

    # The scenario talks about "property and casualty obligations". The database
    # was populated with the canonical title "Property & Casualty".  We perform a
    # simple, case-insensitive lookup to find a matching entry programmatically
    # rather than hard-coding the string directly.
    target_category = None
    for cat in available_categories:
        if cat.lower().startswith("property"):
            target_category = cat
            break

    if target_category is None:
        raise RuntimeError("Could not locate Property & Casualty category in DB")

    # -------------------------------------------------------------
    # 2) Pull the relevant numeric figures using purpose-built APIs
    # -------------------------------------------------------------
    total_obligation = get_total_obligations(target_category)
    due_lt_one_year = get_less_than_one_year_due(target_category)

    # ---------------------------------------------
    # 3) Convert raw numbers to a human-readable %
    # ---------------------------------------------
    answer = calculate_percentage(due_lt_one_year, total_obligation, decimals=1)

    # -----------------------
    # 4) Persist the outcome
    # -----------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
