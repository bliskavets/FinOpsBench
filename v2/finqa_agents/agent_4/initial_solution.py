import argparse
import re

def parse_net_revenues(text: str):
    """Return tuple (rev_2007, rev_2008) as floats parsed from the text."""
    # regex will look for lines containing the year and the number (may have $ sign and commas)
    pattern_2007 = re.compile(r"2007\s+net\s+revenue[^\d]*(?P<num>[\d,.]+)")
    pattern_2008 = re.compile(r"2008\s+net\s+revenue[^\d]*(?P<num>[\d,.]+)")

    match_2007 = pattern_2007.search(text)
    match_2008 = pattern_2008.search(text)

    if not (match_2007 and match_2008):
        raise ValueError("Could not find both 2007 and 2008 net revenues in the provided text.")

    def to_float(num_str):
        return float(num_str.replace(",", ""))

    rev_2007 = to_float(match_2007.group("num"))
    rev_2008 = to_float(match_2008.group("num"))
    return rev_2007, rev_2008


def compute_growth(rev_2007: float, rev_2008: float) -> str:
    """Compute percentage growth from 2007 to 2008 and format as string with one decimal and % sign."""
    growth = (rev_2008 - rev_2007) / rev_2007 * 100
    # round to one decimal as in the expected answer
    growth_rounded = round(growth, 1)
    # Handle negative zero edge-case (-0.0)
    if growth_rounded == 0:
        growth_rounded = abs(growth_rounded)
    return f"{growth_rounded:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # The complete scenario text (description + table)
    scenario_text = """
    entergy louisiana , llc management's financial discussion and analysis net revenue 2008 compared to 2007 net revenue consists of operating revenues net of : 1 ) fuel , fuel-related expenses , and gas purchased for resale , 2 ) purchased power expenses , and 3 ) other regulatory charges .
    following is an analysis of the change in net revenue comparing 2008 to 2007 .
    amount ( in millions ) .

    ----
    Table:

    ||amount ( in millions )|
    |-|-|
    |2007 net revenue|$ 991.1|
    |retail electric price|-17.1 ( 17.1 )|
    |purchased power capacity|-12.0 ( 12.0 )|
    |net wholesale revenue|-7.4 ( 7.4 )|
    |other|4.6|
    |2008 net revenue|$ 959.2|
    ----

    the retail electric price variance is primarily due to the cessation of the interim storm recovery through the formula rate plan upon the act 55 financing of storm costs and a credit passed on to customers as a result of the act 55 storm cost financing , partially offset by increases in the formula rate plan effective october 2007 .
    refer to "hurricane rita and hurricane katrina" and "state and local rate regulation" below for a discussion of the interim recovery of storm costs , the act 55 storm cost financing , and the formula rate plan filing .
    the purchased power capacity variance is due to the amortization of deferred capacity costs effective september 2007 as a result of the formula rate plan filing in may 2007 .
    purchased power capacity costs are offset in base revenues due to a base rate increase implemented to recover incremental deferred and ongoing purchased power capacity charges .
    see "state and local rate regulation" below for a discussion of the formula rate plan filing .
    the net wholesale revenue variance is primarily due to provisions recorded for potential rate refunds related to the treatment of interruptible load in pricing entergy system affiliate sales .
    gross operating revenue and , fuel and purchased power expenses gross operating revenues increased primarily due to an increase of $ 364.7 million in fuel cost recovery revenues due to higher fuel rates offset by decreased usage .
    the increase was partially offset by a decrease of $ 56.8 million in gross wholesale revenue due to a decrease in system agreement rough production cost equalization credits .
    fuel and purchased power expenses increased primarily due to increases in the average market prices of natural gas and purchased power , partially offset by a decrease in the recovery from customers of deferred fuel costs. .
    """

    rev_2007, rev_2008 = parse_net_revenues(scenario_text)
    answer = compute_growth(rev_2007, rev_2008)

    # write answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()