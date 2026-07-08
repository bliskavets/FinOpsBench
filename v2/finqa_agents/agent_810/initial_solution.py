import argparse, re, json, sys, os

def extract_amortized_amounts(text: str, years):
    """Extract the dollar amounts (in millions) that are linked with the given years
    and the phrase "amortized to revenue" in the surrounding context.
    This is a very light-weight parser that searches for patterns like
    "$ 53 million in 2009" etc.
    """
    # Regex will capture (amount, year) pairs
    pattern = re.compile(r"\$\s*([\d,]+)\s+million\s+in\s+(" + "|".join(map(str, years)) + ")")
    matches = pattern.findall(text)
    amounts = []
    for amount_str, year in matches:
        # Remove any comma in thousand separators
        amount_int = int(amount_str.replace(",", ""))
        amounts.append((int(year), amount_int))
    return amounts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the resulting answer")
    args = parser.parse_args()

    # The scenario description including the relevant sentence
    scenario_text = (
        "entergy corporation and subsidiaries notes to financial statements amount ( in millions ) .\n"
        "subsequent to the closing , entergy received approximately $ 6 million from consumers energy company as part of the post-closing adjustment defined in the asset sale agreement .\n"
        "the post-closing adjustment amount resulted in an approximately $ 6 million reduction in plant and a corresponding reduction in other liabilities .\n"
        "for the ppa , which was at below-market prices at the time of the acquisition , non-utility nuclear will amortize a liability to revenue over the life of the agreement .\n"
        "the amount that will be amortized each period is based upon the difference between the present value calculated at the date of acquisition of each year's difference between revenue under the agreement and revenue based on estimated market prices .\n"
        "amounts amortized to revenue were $ 53 million in 2009 , $ 76 million in 2008 , and $ 50 million in 2007 .\n"
        "the amounts to be amortized to revenue for the next five years will be $ 46 million for 2010 , $ 43 million for 2011 , $ 17 million in 2012 , $ 18 million for 2013 , and $ 16 million for 2014 .\n"
        "nypa value sharing agreements non-utility nuclear's purchase of the fitzpatrick and indian point 3 plants from nypa included value sharing agreements with nypa .\n"
        "in october 2007 , non-utility nuclear and nypa amended and restated the value sharing agreements to clarify and amend certain provisions of the original terms .\n"
        "under the amended value sharing agreements , non-utility nuclear will make annual payments to nypa based on the generation output of the indian point 3 and fitzpatrick plants from january 2007 through december 2014 .\n"
        "non-utility nuclear will pay nypa $ 6.59 per mwh for power sold from indian point 3 , up to an annual cap of $ 48 million , and $ 3.91 per mwh for power sold from fitzpatrick , up to an annual cap of $ 24 million .\n"
        "the annual payment for each year's output is due by january 15 of the following year .\n"
        "non-utility nuclear will record its liability for payments to nypa as power is generated and sold by indian point 3 and fitzpatrick .\n"
        "an amount equal to the liability will be recorded to the plant asset account as contingent purchase price consideration for the plants .\n"
        "in 2009 , 2008 , and 2007 , non-utility nuclear recorded $ 72 million as plant for generation during each of those years .\n"
        "this amount will be depreciated over the expected remaining useful life of the plants .\n"
        "in august 2008 , non-utility nuclear entered into a resolution of a dispute with nypa over the applicability of the value sharing agreements to its fitzpatrick and indian point 3 nuclear power plants after the planned spin-off of the non-utility nuclear business .\n"
        "under the resolution , non-utility nuclear agreed not to treat the separation as a \"cessation event\" that would terminate its obligation to make the payments under the value sharing agreements .\n"
        "as a result , after the spin-off transaction , enexus will continue to be obligated to make payments to nypa under the amended and restated value sharing agreements. ."
    )

    # Years we are interested in (the last three years mentioned)
    years_of_interest = [2009, 2008, 2007]

    # Extract the (year, amount) pairs tied to those years
    extracted = extract_amortized_amounts(scenario_text, years_of_interest)

    # Sum the amounts
    total_amount = sum(amount for _year, amount in extracted)

    # Prepare answer as string (in millions)
    answer = str(total_amount)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
