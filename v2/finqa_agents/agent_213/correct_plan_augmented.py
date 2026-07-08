import argparse
from pathlib import Path

# Import the *augmented* toolbox – the agent will have access to the same set.
from tools_augmented import (
    list_statement_years,
    get_statement_id_by_year,
    list_line_item_names,
    get_line_item_amount,
    compute_percentage_change,
)


# ---------------------------------------------------------------------------
# Correct plan for the *augmented* environment
# ---------------------------------------------------------------------------
# The purpose of this script is to demonstrate the canonical chain-of-thought
# (i.e. the precise sequence of tool calls) that leads to the final answer
# for the question:
#
#     "What is the growth rate in the interest income in 2017 relative to 2016?"
#
# The code intentionally walks through *several* steps so that the evaluation
# harness can verify that every required tool indeed participates in the
# reasoning path.  No agentic features are used here – everything is executed
# deterministically.
# ---------------------------------------------------------------------------

def main(output_path: str):
    # ------------------------------------------------------------------
    # 1) Discover which fiscal years are present in the DB.
    # ------------------------------------------------------------------
    available_years = list_statement_years()
    if 2016 not in available_years or 2017 not in available_years:
        raise RuntimeError("Required fiscal years (2016 & 2017) are missing from the DB.")

    # ------------------------------------------------------------------
    # 2) Obtain the *statement_id* for each of the two target years.
    # ------------------------------------------------------------------
    stmt_2016 = get_statement_id_by_year(2016)
    stmt_2017 = get_statement_id_by_year(2017)

    # ------------------------------------------------------------------
    # 3) (Optional, but emphasises multi-hop) – Inspect what line-items are
    #    available for the 2017 statement so an agent could figure out the
    #    correct label for interest income.
    # ------------------------------------------------------------------
    _ = list_line_item_names(stmt_2017)  # the return value is not used further

    # ------------------------------------------------------------------
    # 4) Retrieve the actual *interest_income* amounts for both years.
    # ------------------------------------------------------------------
    income_2016 = get_line_item_amount(stmt_2016, "interest_income")
    income_2017 = get_line_item_amount(stmt_2017, "interest_income")

    # ------------------------------------------------------------------
    # 5) Compute the year-over-year percentage change.
    # ------------------------------------------------------------------
    growth_pct = compute_percentage_change(income_2017, income_2016, digits=1)

    # Format as requested (e.g. "-3.5%")
    answer = f"{growth_pct}%"

    # ------------------------------------------------------------------
    # 6) Persist the answer so the evaluation harness can compare it with the
    #    agent's output.
    # ------------------------------------------------------------------
    Path(output_path).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ground-truth plan for augmented environment")
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    main(args.output)