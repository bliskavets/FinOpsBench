import re, argparse, json, sys, textwrap

def extract_number(pattern, text, group_index=1):
    m = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    if not m:
        raise ValueError(f"Pattern not found: {pattern}")
    return float(m.group(group_index))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # The scenario description including the table excerpt (kept as raw string for easier parsing)
    scenario = textwrap.dedent(r"""
    item 7a .
    quantitative and qualitative disclosures about market risk ( amounts in millions ) in the normal course of business , we are exposed to market risks related to interest rates , foreign currency rates and certain balance sheet items .
    from time to time , we use derivative instruments , pursuant to established guidelines and policies , to manage some portion of these risks .
    derivative instruments utilized in our hedging activities are viewed as risk management tools and are not used for trading or speculative purposes .
    interest rates our exposure to market risk for changes in interest rates relates primarily to the fair market value and cash flows of our debt obligations .
    the majority of our debt ( approximately 93% ( 93 % ) and 89% ( 89 % ) as of december 31 , 2016 and 2015 , respectively ) bears interest at fixed rates .
    we do have debt with variable interest rates , but a 10% ( 10 % ) increase or decrease in interest rates would not be material to our interest expense or cash flows .
    the fair market value of our debt is sensitive to changes in interest rates , and the impact of a 10% ( 10 % ) change in interest rates is summarized below .
    increase/ ( decrease ) in fair market value as of december 31 , 10% ( 10 % ) increase in interest rates 10% ( 10 % ) decrease in interest rates .

    |as of december 31,|increase/ ( decrease ) in fair market value 10% ( 10 % ) increasein interest rates|increase/ ( decrease ) in fair market value 10% ( 10 % ) decreasein interest rates|
    |-|-|-|
    |2016|$ -26.3 ( 26.3 )|$ 26.9|
    |2015|-33.7 ( 33.7 )|34.7|

    we have used interest rate swaps for risk management purposes to manage our exposure to changes in interest rates .
    we do not have any interest rate swaps outstanding as of december 31 , 2016 .
    we had $ 1100.6 of cash , cash equivalents and marketable securities as of december 31 , 2016 that we generally invest in conservative , short-term bank deposits or securities .
    the interest income generated from these investments is subject to both domestic and foreign interest rate movements .
    during 2016 and 2015 , we had interest income of $ 20.1 and $ 22.8 , respectively .
    based on our 2016 results , a 100 basis-point increase or decrease in interest rates would affect our interest income by approximately $ 11.0 , assuming that all cash , cash equivalents and marketable securities are impacted in the same manner and balances remain constant from year-end 2016 levels .
    foreign currency rates we are subject to translation and transaction risks related to changes in foreign currency exchange rates .
    """)

    # 1. extract cash/cash equivalents balance at 2016 year-end
    cash_pattern = r"we had \$\s*([0-9]+(?:\.[0-9]+)?)\s+of cash , cash equivalents and marketable securities as of december 31 , 2016"
    cash_balance = extract_number(cash_pattern, scenario)

    # 2. extract the pair of interest income figures for 2016 and 2015, respectively.
    #    The sentence says: "during 2016 and 2015 , we had interest income of $ 20.1 and $ 22.8 , respectively ."
    interest_pattern = r"during 2016 and 2015 , we had interest income of \$\s*([0-9]+(?:\.[0-9]+)?)\s+and \$\s*([0-9]+(?:\.[0-9]+)?)"
    m = re.search(interest_pattern, scenario, flags=re.IGNORECASE | re.DOTALL)
    if not m:
        raise ValueError("Could not locate interest income figures for 2016 & 2015.")
    interest_2016 = float(m.group(1))
    interest_2015 = float(m.group(2))

    # 3. Compute the percentage of cash & equivalents represented by interest income for 2015
    percent = (interest_2015 / cash_balance) * 100.0

    # Round to one decimal place (consistent with answer 2.1%)
    percent_rounded = round(percent, 1)

    # Prepare answer string
    answer = f"{percent_rounded}%"

    # Write answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()