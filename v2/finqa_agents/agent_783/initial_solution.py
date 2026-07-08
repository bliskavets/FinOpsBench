import re
import argparse

def extract_number(text, pattern):
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    return float(match.group(1))

def compute_percentage(value_part, value_total):
    return round((value_part / value_total) * 100)

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of tangible book value composed of cash & equivalents + fund holdings.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Scenario description as provided
    scenario = (
        "administrative fees , which increased $ 5.8 million to $ 353.9 million , are generally offset by related operating expenses that are incurred to provide services to the funds and their investors .\n"
        "our largest expense , compensation and related costs , increased $ 18.4 million or 2.3% ( 2.3 % ) from 2007 .\n"
        "this increase includes $ 37.2 million in salaries resulting from an 8.4% ( 8.4 % ) increase in our average staff count and an increase of our associates 2019 base salaries at the beginning of the year .\n"
        "at december 31 , 2008 , we employed 5385 associates , up 6.0% ( 6.0 % ) from the end of 2007 , primarily to add capabilities and support increased volume-related activities and other growth over the past few years .\n"
        "over the course of 2008 , we slowed the growth of our associate base from earlier plans and the prior year .\n"
        "we also reduced our annual bonuses $ 27.6 million versus the 2007 year in response to unfavorable financial market conditions that negatively impacted our operating results .\n"
        "the balance of the increase is attributable to higher employee benefits and employment-related expenses , including an increase of $ 5.7 million in stock-based compensation .\n"
        "after higher spending during the first quarter of 2008 versus 2007 , investor sentiment in the uncertain and volatile market environment caused us to reduce advertising and promotion spending , which for the year was down $ 3.8 million from 2007 .\n"
        "occupancy and facility costs together with depreciation expense increased $ 18 million , or 12% ( 12 % ) compared to 2007 .\n"
        "we expanded and renovated our facilities in 2008 to accommodate the growth in our associates to meet business demands .\n"
        "other operating expenses were up $ 3.3 million from 2007 .\n"
        "we increased our spending $ 9.8 million , primarily for professional fees and information and other third-party services .\n"
        "reductions in travel and charitable contributions partially offset these increases .\n"
        "our non-operating investment activity resulted in a net loss of $ 52.3 million in 2008 as compared to a net gain of $ 80.4 million in 2007 .\n"
        "this change of $ 132.7 million is primarily attributable to losses recognized in 2008 on our investments in sponsored mutual funds , which resulted from declines in financial market values during the year. .\n"
        "we recognized other than temporary impairments of our investments in sponsored mutual funds because of declines in fair value below cost for an extended period .\n"
        "the significant declines in fair value below cost that occurred in 2008 were generally attributable to adverse market conditions .\n"
        "in addition , income from money market and bond fund holdings was $ 19.3 million lower than in 2007 due to the significantly lower interest rate environment of 2008 .\n"
        "lower interest rates also led to substantial capital appreciation on our $ 40 million holding of u.s .\n"
        "treasury notes that we sold in december 2008 at a $ 2.6 million gain .\n"
        "the 2008 provision for income taxes as a percentage of pretax income is 38.4% ( 38.4 % ) , up from 37.7% ( 37.7 % ) in 2007 , primarily to reflect changes in state income tax rates and regulations and certain adjustments made prospectively based on our annual income tax return filings for 2007 .\n"
        "c a p i t a l r e s o u r c e s a n d l i q u i d i t y .\n"
        "during 2009 , stockholders 2019 equity increased from $ 2.5 billion to $ 2.9 billion .\n"
        "we repurchased nearly 2.3 million common shares for $ 67 million in 2009 .\n"
        "tangible book value is $ 2.2 billion at december 31 , 2009 , and our cash and cash equivalents and our mutual fund investment holdings total $ 1.4 billion .\n"
        "given the availability of these financial resources , we do not maintain an available external source of liquidity .\n"
        "on january 20 , 2010 , we purchased a 26% ( 26 % ) equity interest in uti asset management company and an affiliate for $ 142.4 million .\n"
        "we funded the acquisition from our cash holdings .\n"
        "in addition to the pending uti acquisition , we had outstanding commitments to fund other investments totaling $ 35.4 million at december 31 , 2009 .\n"
        "we presently anticipate funding 2010 property and equipment expenditures of about $ 150 million from our cash balances and operating cash inflows .\n"
        "22 t .\n"
        "rowe price group annual report 2009 ."
    )

    tangible_pattern = r"tangible book value is \$\s*([\d\.]+)\s*billion"
    cash_pattern = r"cash and cash equivalents and our mutual fund investment holdings total \$\s*([\d\.]+)\s*billion"

    tangible_value = extract_number(scenario, tangible_pattern)
    cash_value = extract_number(scenario, cash_pattern)

    percentage = compute_percentage(cash_value, tangible_value)

    answer = f"{percentage}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()