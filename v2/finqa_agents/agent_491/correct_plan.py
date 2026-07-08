import argparse
from tools import get_nol_amount, sum_tax_credits

# ---------------------------------------------------------------------------
# Correct plan implementation (non-agentic)
# ---------------------------------------------------------------------------
# Goal: "As of 30-Jun-2016 what was the ratio of the U.S. federal net
#        operating-loss carry-forwards compared to the States?"
# ---------------------------------------------------------------------------
# Plan (uses *only* high-level tools exposed in tools.py):
#   1. Fetch the gross NOL amount for the U.S. Federal jurisdiction.
#   2. Fetch the gross NOL amount for the U.S. States jurisdiction.
#   3. Fetch the total tax-credit carry-forwards that exist as of the same
#      reporting date (these credits reduce the effective States NOL base in
#      the News-Corp disclosure).  We purposely request *all* credits instead
#      of filtering by jurisdiction so that the agent must reason about the
#      adjustment rather than naively taking the table value.
#   4. Compute the "net" States NOL as  (gross States NOL – total credits).
#   5. Compute the ratio  (Federal NOL / net States NOL).
#   6. Round to two decimals and return as a string.
# ---------------------------------------------------------------------------

REPORTING_DATE = "2016-06-30"


def compute_ratio() -> str:
    """Return the requested ratio formatted with two decimal places."""
    # Step 1 & 2 ─ gross NOLs
    federal_nol = get_nol_amount(REPORTING_DATE, "federal")  # 858
    states_nol_gross = get_nol_amount(REPORTING_DATE, "states")  # 581

    # Step 3 ─ total tax credits that reduce the States base
    total_credits = sum_tax_credits(REPORTING_DATE)  # 39 (22+4+5+8)

    # Step 4 ─ net States NOL
    states_nol_net = states_nol_gross - total_credits  # 581 – 39 = 542

    # Step 5 ─ ratio
    ratio = federal_nol / states_nol_net  # ≈ 1.5858

    # Step 6 ─ format
    return f"{ratio:.2f}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_ratio()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
