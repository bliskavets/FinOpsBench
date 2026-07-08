import re
import argparse

SCENARIO_TEXT = """
proceeds from the sale of equity securities .
from time to time , we raise funds through public offerings of our equity securities .
in addition , we receive proceeds from sales of our equity securities pursuant to our stock option and stock purchase plans .
for the year ended december 31 , 2004 , we received approximately $ 40.6 million in proceeds from sales of shares of our class a common stock and the common stock of atc mexico pursuant to our stock option and stock purchase plans .
financing activities during the year ended december 31 , 2004 , we took several actions to increase our financial flexibility and reduce our interest costs .
new credit facility .
in may 2004 , we refinanced our previous credit facility with a new $ 1.1 billion senior secured credit facility .
at closing , we received $ 685.5 million of net proceeds from the borrowings under the new facility , after deducting related expenses and fees , approximately $ 670.0 million of which we used to repay principal and interest under the previous credit facility .
we used the remaining net proceeds of $ 15.5 million for general corporate purposes , including the repurchase of other outstanding debt securities .
"""


def extract_number(pattern: str, text: str) -> float:
    """Helper that extracts the first floating number that follows a given regex pattern."""
    regex = re.compile(pattern, flags=re.IGNORECASE | re.MULTILINE)
    m = regex.search(text)
    if not m:
        raise ValueError(f"Pattern '{pattern}' not found in the scenario text")
    # remove potential commas inside the number (e.g. 1,234.5)
    number_str = m.group(1).replace(",", "")
    return float(number_str)


def compute_processing_fee_percent(scenario: str) -> float:
    """
    The question asks for the percent of the processing fees and expenses associated
    with the loan facility taken in May 2004.

    The narrative tells us:
      • Net proceeds received at closing              →  $685.5 million
      • Amount applied to repay the previous facility →  $670.0 million
      • Remaining net proceeds                        →  $15.5 million

    The processing fees & expenses are inferred from the portion of the net proceeds
    that did not go toward repayment, i.e. the $15.5 million.  Expressed as a
    percentage of the total net proceeds ($685.5 million):

        15.5 / 685.5 × 100 ≈ 2.26 % ≈ 2.3 %
    """
    # Find the two monetary figures mentioned above.
    net_proceeds = extract_number(r"received \$\s*([0-9]+(?:\.[0-9]+)?)\s*million of net proceeds", scenario)
    repay_amount = extract_number(r"approximately \$\s*([0-9]+(?:\.[0-9]+)?)\s*million of which we used to repay", scenario)

    remaining = net_proceeds - repay_amount  # this should be 15.5 according to the text
    percent = (remaining / net_proceeds) * 100
    # round to one decimal place as done in the expected answer
    return round(percent, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    percent = compute_processing_fee_percent(SCENARIO_TEXT)
    answer = f"{percent}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()