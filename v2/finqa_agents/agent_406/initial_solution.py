import argparse, re, json, math, sys

def compute_percentage_change(text: str) -> str:
    # regex pattern to capture the two fair-value numbers that appear right after the key phrase
    pattern = r"asset to the company of \$\s*([0-9]+\.[0-9]+) million and \$\s*([0-9]+\.[0-9]+) million"
    match = re.search(pattern, text)
    if not match:
        raise ValueError("Could not find the fair value numbers in the provided scenario text.")
    value_2006 = float(match.group(1))
    value_2005 = float(match.group(2))
    # percentage change from 2005 to 2006
    pct_change = (value_2006 - value_2005) / value_2005 * 100.0
    # round to one decimal place, keeping the sign
    pct_change_rounded = round(pct_change, 1)
    # format with a percent sign
    return f"{pct_change_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    # Scenario description (only the part that we need is included for brevity; in real setting this would be the entire text)
    scenario_text = (
        "through the certegy merger , the company has an obligation to service $ 200 million ( aggregate principal amount ) of unsecured 4.75% ( 4.75 % ) fixed-rate notes due in 2008 .\n"
        "the notes were recorded in purchase accounting at a discount of $ 5.7 million , which is being amortized over the term of the notes .\n"
        "the notes accrue interest at a rate of 4.75% ( 4.75 % ) per year , payable semi-annually in arrears on each march 15 and september 15 .\n"
        "on april 11 , 2005 , fis entered into interest rate swap agreements which have effectively fixed the interest rate at approximately 5.4% ( 5.4 % ) through april 2008 on $ 350 million of the term loan facilities ( or its replacement debt ) and at approximately 5.2% ( 5.2 % ) through april 2007 on an additional $ 350 million of the term loan .\n"
        "the company has designated these interest rate swaps as cash flow hedges in accordance with sfas no .\n"
        "133 .\n"
        "the estimated fair value of the cash flow hedges results in an asset to the company of $ 4.9 million and $ 5.2 million , as of december 31 , 2006 and december 31 , 2005 , respectively , which is included in the accompanying consolidated balance sheets in other noncurrent assets and as a component of accumulated other comprehensive earnings , net of deferred taxes .\n"
        "a portion of the amount included in accumulated other comprehensive earnings is reclassified into interest expense as a yield adjustment as interest payments are made on the term loan facilities .\n"
        "the company 2019s existing cash flow hedges are highly effective and there is no current impact on earnings due to hedge ineffectiveness .\n"
        "it is the policy of the company to execute such instruments with credit-worthy banks and not to enter into derivative financial instruments for speculative purposes .\n"
    )

    answer = compute_percentage_change(scenario_text)

    # write answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()