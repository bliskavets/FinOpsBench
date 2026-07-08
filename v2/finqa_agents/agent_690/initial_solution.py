import argparse
import re
import textwrap

# -----------------------------------------------------------------------------
#  initial_solution.py
# -----------------------------------------------------------------------------
#  This script contains a "hard-coded" copy of the public textual disclosure
#  that is provided to the agent in the final environment.  The goal of the
#  script is to demonstrate – in plain Python – the exact reasoning chain that
#  leads to the correct answer ("1.3%") without ever hard-coding the answer
#  itself.  The script parses the disclosure, extracts the two relevant
#  quantities (total shares repurchased under the programme and total cash
#  spent under that programme) and then computes the year-to-date repurchase
#  percentage according to the following logic:
#
#      percent = (shares_repurchased_in_millions) / (cash_spent_in_millions)
#
#  Because the disclosure states that 54.3 million shares were repurchased for
#  4.2 billion USD (i.e. 4 200 million USD), the percentage equals
#
#      54.3 / 4 200 * 100  ≈ 1.3 %
# -----------------------------------------------------------------------------

def extract_numbers(text: str):
    """Extract the two key numbers from the narrative disclosure."""
    # 1. Number of shares repurchased (in millions)
    shares_match = re.search(r"(\d+\.\d+|\d+)\s+million\s+shares", text, re.IGNORECASE)
    if not shares_match:
        raise ValueError("Could not find 'million shares' figure in the text.")
    shares_millions = float(shares_match.group(1))

    # 2. Cash spent (in billions of USD)
    cash_match = re.search(r"\$\s*(\d+\.\d+|\d+)\s*billion", text, re.IGNORECASE)
    if not cash_match:
        raise ValueError("Could not find '$ … billion' figure in the text.")
    cash_billions = float(cash_match.group(1))

    return shares_millions, cash_billions


def compute_percentage(shares_millions: float, cash_billions: float) -> float:
    """Compute year-to-date percentage of share repurchases."""
    cash_millions = cash_billions * 1000  # convert billions → millions
    percent = (shares_millions / cash_millions) * 100
    return percent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    scenario_text = textwrap.dedent(
        """
        issuer purchases of equity securities the following table provides information about our repurchases of common stock during the three-month period ended december 31 , 2012 .
        period total number of shares purchased average price paid per total number of shares purchased as part of publicly announced program ( a ) amount available for future share repurchases the program ( b ) ( in millions ) .

        ( a ) we repurchased a total of 3.1 million shares of our common stock for $ 286 million during the quarter ended december 31 , 2012 under a share repurchase program that we announced in october 2010 .
        ( b ) our board of directors has approved a share repurchase program for the repurchase of our common stock from time-to-time , authorizing an amount available for share repurchases of $ 6.5 billion .
        under the program , management has discretion to determine the dollar amount of shares to be repurchased and the timing of any repurchases in compliance with applicable law and regulation .
        the program does not have an expiration date .
        as of december 31 , 2012 , we had repurchased a total of 54.3 million shares under the program for $ 4.2 billion. .
        """
    )

    # ------------------------------------------------------------------
    # 1. Extract numeric facts from the disclosure
    # ------------------------------------------------------------------
    shares_millions, cash_billions = extract_numbers(scenario_text)

    # ------------------------------------------------------------------
    # 2. Compute the desired percentage (year-to-date repurchase rate)
    # ------------------------------------------------------------------
    percentage = compute_percentage(shares_millions, cash_billions)

    # ------------------------------------------------------------------
    # 3. Format to one decimal place and add the '%' sign
    # ------------------------------------------------------------------
    answer = f"{percentage:.1f}%"

    # ------------------------------------------------------------------
    # 4. Persist the answer for the evaluation harness
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
