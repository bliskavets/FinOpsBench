import re
import argparse

def extract_number(pattern: str, text: str) -> float:
    """Utility to extract the first floating number captured by a regex pattern."""
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    # Remove commas from captured numeric string then convert to float
    num_str = match.group(1).replace(",", "")
    return float(num_str)


def compute_average_return(scenario_text: str) -> str:
    """Compute the average return (as a percentage string) for 2013."""

    # Pattern to capture the cash & equivalents balance as of Dec 31, 2013
    balance_pattern = r"we had \$\s*([\d,.]+)\s+of cash[\s\S]*?as of december 31\s*,\s*2013"

    # Pattern to capture the interest income for 2013
    income_pattern = r"during\s+2013[\s\S]*?interest income of \$\s*([\d,.]+)"

    balance = extract_number(balance_pattern, scenario_text)
    income = extract_number(income_pattern, scenario_text)

    average_return = income / balance  # decimal form, e.g., 0.01504

    # Convert to percentage with one decimal place (e.g., 1.5%)
    percentage_str = f"{average_return * 100:.1f}%"
    return percentage_str


def main():
    parser = argparse.ArgumentParser(description="Compute average return for 2013 cash investments.")
    parser.add_argument("--output", required=True, help="Path to output file where answer will be written.")
    args = parser.parse_args()

    # The scenario text provided in the prompt (without the table).
    scenario_text = (
        "item 7a .\n"
        "quantitative and qualitative disclosures about market risk ( amounts in millions ) in the normal course of business , we are exposed to market risks related to interest rates , foreign currency rates and certain balance sheet items .\n"
        "from time to time , we use derivative instruments , pursuant to established guidelines and policies , to manage some portion of these risks .\n"
        "derivative instruments utilized in our hedging activities are viewed as risk management tools and are not used for trading or speculative purposes .\n"
        "interest rates our exposure to market risk for changes in interest rates relates primarily to the fair market value and cash flows of our debt obligations .\n"
        "the majority of our debt ( approximately 89% ( 89 % ) and 93% ( 93 % ) as of december 31 , 2013 and 2012 , respectively ) bears interest at fixed rates .\n"
        "we do have debt with variable interest rates , but a 10% ( 10 % ) increase or decrease in interest rates would not be material to our interest expense or cash flows .\n"
        "the fair market value of our debt is sensitive to changes in interest rates , and the impact of a 10% ( 10 % ) change in interest rates is summarized below .\n"
        "increase/ ( decrease ) in fair market value as of december 31 , 10% ( 10 % ) increase in interest rates 10% ( 10 % ) decrease in interest rates .\n"
        "we have used interest rate swaps for risk management purposes to manage our exposure to changes in interest rates .\n"
        "we do not have any interest rate swaps outstanding as of december 31 , 2013 .\n"
        "we had $ 1642.1 of cash , cash equivalents and marketable securities as of december 31 , 2013 that we generally invest in conservative , short-term bank deposits or securities .\n"
        "the interest income generated from these investments is subject to both domestic and foreign interest rate movements .\n"
        "during 2013 and 2012 , we had interest income of $ 24.7 and $ 29.5 , respectively .\n"
        "based on our 2013 results , a 100-basis-point increase or decrease in interest rates would affect our interest income by approximately $ 16.4 , assuming that all cash , cash equivalents and marketable securities are impacted in the same manner and balances remain constant from year-end 2013 levels .\n"
        "foreign currency rates we are subject to translation and transaction risks related to changes in foreign currency exchange rates .\n"
        "since we report revenues and expenses in u.s .\n"
        "dollars , changes in exchange rates may either positively or negatively affect our consolidated revenues and expenses ( as expressed in u.s .\n"
        "dollars ) from foreign operations .\n"
        "the primary foreign currencies that impacted our results during 2013 were the australian dollar , brazilian real , euro , japanese yen and the south african rand .\n"
        "based on 2013 exchange rates and operating results , if the u.s .\n"
        "dollar were to strengthen or weaken by 10% ( 10 % ) , we currently estimate operating income would decrease or increase between 3% ( 3 % ) and 4% ( 4 % ) , assuming that all currencies are impacted in the same manner and our international revenue and expenses remain constant at 2013 levels .\n"
        "the functional currency of our foreign operations is generally their respective local currency .\n"
        "assets and liabilities are translated at the exchange rates in effect at the balance sheet date , and revenues and expenses are translated at the average exchange rates during the period presented .\n"
        "the resulting translation adjustments are recorded as a component of accumulated other comprehensive loss , net of tax , in the stockholders 2019 equity section of our consolidated balance sheets .\n"
        "our foreign subsidiaries generally collect revenues and pay expenses in their functional currency , mitigating transaction risk .\n"
        "however , certain subsidiaries may enter into transactions in currencies other than their functional currency .\n"
        "assets and liabilities denominated in currencies other than the functional currency are susceptible to movements in foreign currency until final settlement .\n"
        "currency transaction gains or losses primarily arising from transactions in currencies other than the functional currency are included in office and general expenses .\n"
        "we have not entered into a material amount of foreign currency forward exchange contracts or other derivative financial instruments to hedge the effects of potential adverse fluctuations in foreign currency exchange rates. ."
    )

    answer = compute_average_return(scenario_text)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
