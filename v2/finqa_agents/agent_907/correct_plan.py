import argparse

from tools import (
    get_long_term_debt_obligation_amount,
    calculate_percentage,
)

"""correct_plan.py
This script represents the *gold* (non-agentic) solution for the current
synthetic environment.  It demonstrates how a deterministic program could
answer the question by using ONLY the public tools that are exposed to the
future agent.

Question (for reference only):
    "In 2007 what was the percent of the total long-term debt obligations?"

High-level plan implemented below:
    1. Retrieve the TOTAL long-term debt obligations using the dedicated tool.
    2. Retrieve the 2007 long-term debt obligations using the same tool with a
       different argument.
    3. Compute the percentage of the 2007 amount relative to the TOTAL using
       the helper tool `calculate_percentage`.
    4. Persist the answer (as a string, e.g. "30.3%") to the path specified by
       the --output CLI argument.

The script purposefully mimics the multi-hop reasoning the agent will need to
perform: two information-retrieval tool calls followed by a calculation tool
call.
"""

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the percent of long-term debt obligations due in 2007, using only the provided tools.")
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the final answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 & 2: fetch numerical data via the database-backed tools
    # ------------------------------------------------------------------
    total_debt = get_long_term_debt_obligation_amount("total")      # 4 033 (in millions)
    debt_2007  = get_long_term_debt_obligation_amount("2007")       # 1 222 (in millions)

    # ------------------------------------------------------------------
    # Step 3: derive the required percentage
    # ------------------------------------------------------------------
    answer = calculate_percentage(debt_2007, total_debt, precision=1)  # "30.3%"

    # ------------------------------------------------------------------
    # Step 4: persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
