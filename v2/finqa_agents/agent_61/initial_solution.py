import re
import argparse
import math

# Scenario description and table combined (as provided in the prompt)
SCENARIO_DESCRIPTION = r"""
on a regular basis our special asset committee closely monitors loans , primarily commercial loans , that are not included in the nonperforming or accruing past due categories and for which we are uncertain about the borrower 2019s ability to comply with existing repayment terms .
these loans totaled $ .2 billion at both december 31 , 2014 and december 31 , 2013 .
home equity loan portfolio our home equity loan portfolio totaled $ 34.7 billion as of december 31 , 2014 , or 17% ( 17 % ) of the total loan portfolio .
of that total , $ 20.4 billion , or 59% ( 59 % ) , was outstanding under primarily variable-rate home equity lines of credit and $ 14.3 billion , or 41% ( 41 % ) , consisted of closed-end home equity installment loans .
approximately 3% ( 3 % ) of the home equity portfolio was on nonperforming status as of december 31 , 2014 .
... (remaining text omitted for brevity in this embedded string; the regex only needs the first paragraph) ...
"""

def extract_total_loan_portfolio(text: str) -> str:
    """Extract the total loan portfolio size (in billions) from the narrative.

    The narrative states that the home-equity loan portfolio equals X billions and represents Y % of the total.
    Total = X / (Y / 100).
    We round to the nearest whole number because the question expects an integer value in billions.
    """
    # Regex to capture the amount and the percentage that follow the specific wording.
    pattern = re.compile(
        r"home\s+equity\s+loan\s+portfolio\s+totaled\s*\$\s*([\d\.]+)\s*billion[^%]*?([\d\.]+)\s*%",
        re.IGNORECASE | re.DOTALL,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find the required figures in the scenario description.")

    amount_billion = float(match.group(1))  # e.g., 34.7
    percentage = float(match.group(2))      # e.g., 17

    total_portfolio = amount_billion / (percentage / 100.0)  # Convert percentage to fraction

    # Round to nearest integer because question asks "how big ... in billions" and the expected answer is 204
    return str(int(round(total_portfolio)))


def main():
    parser = argparse.ArgumentParser(description="Solve the finance question from scenario description.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = extract_total_loan_portfolio(SCENARIO_DESCRIPTION)

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
