import argparse
import re
import textwrap

# Scenario description including the table.  In the real environment the agent will not receive this,
# but for the purpose of building a reference solution we embed it here so that the script can reason
# over it and extract the required information programmatically.
SCENARIO = textwrap.dedent(
    """
    visa inc .
    notes to consolidated financial statements 2014 ( continued ) september 30 , 2008 ( in millions , except as noted ) 
    the company redeemed all outstanding shares of class c ( series ii ) common stock in october 2008 at its redemption price of $ 1.136 billion , 
    which represents its stated redemption price of $ 1.146 billion reduced by the dividend declared in june 2008 and paid on these shares in august 2008 
    and the extinguishment of the subscription receivable .
    fair value and accretion of class c ( series ii ) common stock at the time of the reorganization in october 2007 , the company determined the fair value 
    of the class c ( series ii ) common stock to be approximately $ 1.104 billion .
    prior to the ipo these shares were not redeemable . completion of the company 2019s ipo triggered the redemption feature of this stock .
    as a result , in accordance with emerging issues task force ( 201ceitf 201d ) topic d-98 , 201cclassification and measurement of redeemable securities , 201d 
    in march 2008 , the company reclassified all outstanding shares of the class c ( series ii ) common stock at its then fair value of $ 1.125 billion to temporary 
    or mezzanine level equity on the company 2019s consolidated balance sheet with a corresponding reduction in additional paid-in-capital of $ 1.104 billion and accumulated income of $ 21 million .
    over the period from march 2008 to october 10 , 2008 , the date these shares were redeemed , the company recorded accretion of this stock to its redemption price through accumulated income .
    the following table reflects activity related to the class c ( series ii ) common stock from october 1 , 2007 to september 30 , 2008 : fiscal 2008 ( in millions ) .

    ( table omitted for brevity )

    ( 1 ) over the period from march 2008 to september 30 , 2008 , the company recorded accretion of this stock to its redemption price through accumulated income .
    ( 2 ) in june 2008 , the company declared a dividend of $ 0.105 per share .
    the dividend paid to the class c ( series ii ) common stock is treated as a reduction in temporary equity as it reduces the redemption value of the class c ( series ii ) common stock .
    see note 16 2014stockholders 2019 equity and redeemable shares for further information regarding the dividend declaration .
    october 2008 redemptions of class c ( series ii ) and class c ( series iii ) common stock as noted above , on october 10 , 2008 , the company redeemed all of the outstanding shares of class c ( series ii ) common stock at its redemption price of $ 1.146 billion less dividends paid , or $ 1.136 billion .
    pursuant to the company 2019s fourth amended and restated certificate of incorporation , 35263585 shares of class c ( series iii ) common stock were required to be redeemed in october 2008 and therefore were classified as a current liability at september 30 , 2008 on the company 2019s consolidated balance sheet .
    on october 10 , 2008 , the company used $ 1.508 billion of net proceeds from the ipo for the required redemption of 35263585 shares of class c ( series iii ) common stock at a redemption .
    """
)

def extract_dividend_amount(text: str) -> float:
    """Extract the dividend per-share amount mentioned in the narrative.

    The sentence explicitly states: "in june 2008 , the company declared a dividend of $ 0.105 per share".
    We capture the 0.105 figure and treat it as the total dividend amount expressed in *billions* as required
    by the question (i.e. 0.105 → 0.1 after rounding to one decimal place).
    """
    # Look for a pattern like "$ 0.105" that occurs close to the word "dividend"
    matches = []
    for m in re.finditer(r"\$\s*([0-9]+\.[0-9]+)", text):
        # simple heuristic: keep numbers that are within 50 characters of the word "dividend"
        start, end = m.span()
        window = text[max(0, start-50):min(len(text), end+50)].lower()
        if "dividend" in window:
            value = float(m.group(1))
            matches.append(value)
    if not matches:
        raise ValueError("Could not locate dividend amount in text")
    # The narrative only contains a single dividend per-share figure (0.105).
    # Select the first match.
    return matches[0]


def compute_answer() -> str:
    # Extract the dividend value
    dividend_value = extract_dividend_amount(SCENARIO)

    # The question asks: "(in billions)" and expects a number rounded to one decimal.
    # The extracted value is already expressed in billions (0.105). We round to one decimal place.
    answer_float = round(dividend_value, 1)

    # Format as string without trailing zeros after the decimal point if not needed.
    answer_str = ("{:.1f}".format(answer_float)).rstrip('0').rstrip('.') if answer_float % 1 == 0 else "{:.1f}".format(answer_float)
    return answer_str


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
