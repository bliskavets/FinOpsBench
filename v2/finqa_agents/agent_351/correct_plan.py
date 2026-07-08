import argparse

# Import the public tool functions we created in tools.py
from tools import (
    get_current_maturities_amount,
    get_total_long_term_debt_maturities,
)

def main():
    parser = argparse.ArgumentParser(description="Compute the requested debt metric using available tools")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Retrieve the numerical inputs via the approved tool layer.
    # ------------------------------------------------------------------
    current_due_thousands = get_current_maturities_amount()      # amount due within 12 months
    total_debt_thousands = get_total_long_term_debt_maturities() # total scheduled long-term debt

    # ------------------------------------------------------------------
    # Step 2: Perform the required calculation.
    #         We need the *portion* (percentage) of total debt that is
    #         coming due within the next 12 months.
    # ------------------------------------------------------------------
    portion_pct = current_due_thousands / total_debt_thousands * 100

    # Round to one decimal place to match the published disclosure style.
    answer = f"{portion_pct:.1f}%"

    # ------------------------------------------------------------------
    # Step 3: Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
