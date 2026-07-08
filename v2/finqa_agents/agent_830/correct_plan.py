import argparse
from tools import calculate_percentage_return

# ---------------------------------------------------------------------------
# Correct plan implementation (non-agentic)
# ---------------------------------------------------------------------------
# 1. Use the high-level abstraction `calculate_percentage_return` from tools.py
#    to compute the cumulative percentage return for both PMI and the S&P 500
#    between December 31 2010 and December 31 2015.
# 2. Subtract the S&P 500 return from the PMI return to obtain the difference.
# 3. Format the answer to two decimal places followed by a percent sign, as
#    stated in the original disclosure and expected by the evaluator.
# ---------------------------------------------------------------------------

START_DATE = "december 31 2010"
END_DATE = "december 31 2015"


def compute_difference() -> str:
    """Compute the required difference in cumulative returns."""
    pmi_return = calculate_percentage_return("PMI", START_DATE, END_DATE)
    sp_return = calculate_percentage_return("S&P 500", START_DATE, END_DATE)

    diff = round(pmi_return - sp_return, 2)
    return f"{diff:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_difference()
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()