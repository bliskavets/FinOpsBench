import re
import argparse

SCENARIO_TEXT = """
item 7a .
quantitative and qualitative disclosures about market risk ( amounts in millions ) in the normal course of business , we are exposed to market risks related to interest rates , foreign currency rates and certain balance sheet items .
from time to time , we use derivative instruments , pursuant to established guidelines and policies , to manage some portion of these risks .
derivative instruments utilized in our hedging activities are viewed as risk management tools and are not used for trading or speculative purposes .
interest rates our exposure to market risk for changes in interest rates relates primarily to the fair market value and cash flows of our debt obligations .
the majority of our debt ( approximately 93% ( 93 % ) and 91% ( 91 % ) as of december 31 , 2012 and 2011 , respectively ) bears interest at fixed rates .
we do have debt with variable interest rates , but a 10% ( 10 % ) increase or decrease in interest rates would not be material to our interest expense or cash flows .
the fair market value of our debt is sensitive to changes in interest rates , and the impact of a 10% ( 10 % ) change in interest rates is summarized below .
increase/ ( decrease ) in fair market value as of december 31 , 10% ( 10 % ) increase in interest rates 10% ( 10 % ) decrease in interest rates .

----
Table:

|as of december 31,|increase/ ( decrease ) in fair market value 10% ( 10 % ) increasein interest rates|increase/ ( decrease ) in fair market value 10% ( 10 % ) decreasein interest rates|
|-|-|-|
|2012|$ -27.5 ( 27.5 )|$ 28.4|
|2011|-7.4 ( 7.4 )|7.7|
----

we have used interest rate swaps for risk management purposes to manage our exposure to changes in interest rates .
during 2012 , we entered into and exited forward-starting interest rate swap agreements to effectively lock in the benchmark rate related to our 3.75% ( 3.75 % ) senior notes due 2023 , which we issued in november 2012 .
we do not have any interest rate swaps outstanding as of december 31 , 2012 .
we had $ 2590.8 of cash , cash equivalents and marketable securities as of december 31 , 2012 that we generally invest in conservative , short-term investment-grade securities .
the interest income generated from these investments is subject to both domestic and foreign interest rate movements .
***during 2012 and 2011 , we had interest income of $ 29.5 and $ 37.8 , respectively .***
based on our 2012 results , a 100 basis point increase or decrease in interest rates would affect our interest income by approximately $ 26.0 , assuming that all cash , cash equivalents and marketable securities are impacted in the same manner and balances remain constant from year-end 2012 levels .
foreign currency rates we are subject to translation and transaction risks related to changes in foreign currency exchange rates .
since we report revenues and expenses in u.s .
dollars , changes in exchange rates may either positively or negatively affect our consolidated revenues and expenses ( as expressed in u.s .
dollars ) from foreign operations .
"""

def extract_interest_income_totals(text: str) -> float:
    """Extract 2012 and 2011 interest income values and return their sum."""
    # Look for the sentence segment containing "interest income of $ <num> and $ <num>"
    pattern = r"interest income of \$\s*([0-9]+(?:\.[0-9]+)?)\s*and\s*\$\s*([0-9]+(?:\.[0-9]+)?)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not find interest income figures in the scenario text.")
    income_2012 = float(match.group(1))
    income_2011 = float(match.group(2))
    return income_2012 + income_2011

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where answer will be written")
    args = parser.parse_args()

    total_interest_income = extract_interest_income_totals(SCENARIO_TEXT)

    # According to the question, the answer should be in millions, already is.
    answer_str = f"{total_interest_income}"

    with open(args.output, "w") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()
