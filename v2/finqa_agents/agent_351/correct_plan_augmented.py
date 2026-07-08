import argparse

# Import the augmented toolset (works on the *augmented* synthetic DB)
from tools_augmented import (
    get_current_maturities_amount,
    get_total_long_term_debt_maturities,
)

def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of long-term debt due in the next 12 months using augmented tools")
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Pull the two key monetary figures via the tool layer.
    # ------------------------------------------------------------------
    current_due_thousands = get_current_maturities_amount()      # 27,000 (in thousands)
    total_debt_thousands   = get_total_long_term_debt_maturities()  # 828,250 (in thousands)

    # ------------------------------------------------------------------
    # Step 2: Compute the requested *portion* (as a percentage).
    # ------------------------------------------------------------------
    portion_pct = current_due_thousands / total_debt_thousands * 100

    # Round to one decimal place, mirroring the company disclosure style.
    answer = f"{portion_pct:.1f}%"  # → "3.3%"

    # ------------------------------------------------------------------
    # Step 3: Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
