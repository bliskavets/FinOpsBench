import argparse, re, textwrap, json

def extract_rental_expenses(text: str):
    """Return a dict {2018: value, 2017: value, 2016: value} of rental expenses in millions."""
    # Compact the text to remove new lines and make regex easier
    compact = " ".join(text.split())
    # Regex looking for the three successive dollar amounts before the explicit years 2018, 2017, 2016
    pattern = (
        r"rental expense for operating leases was approximately \$\s*([\d,]+)\s*million\s*,\s*\$\s*([\d,]+)\s*million\s*,\s*and\s*\$\s*([\d,]+)\s*million\s*"
        r"during the years ended december 31 ,\s*2018\s*,\s*2017\s*and\s*2016"
    )
    m = re.search(pattern, compact, re.IGNORECASE)
    if not m:
        raise ValueError("Could not locate rental expense figures in text")
    exp2018, exp2017, exp2016 = [int(v.replace(",", "")) for v in m.groups()]
    return {2018: exp2018, 2017: exp2017, 2016: exp2016}


def compute_percentage_change(value_start, value_end):
    return (value_end - value_start) / value_start * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Scenario description provided (excerpt relevant portion plus surrounding context)
    scenario_text = textwrap.dedent(
        """
        business subsequent to the acquisition .
        the liabilities for these payments are classified as level 3 liabilities because the related fair value measurement , which is determined using an income approach , includes significant inputs not observable in the market .
        financial assets and liabilities not measured at fair value our debt is reflected on the consolidated balance sheets at cost .
        based on market conditions as of december 31 , 2018 and 2017 , the fair value of our credit agreement borrowings reasonably approximated the carrying values of $ 1.7 billion and $ 2.0 billion , respectively .
        in addition , based on market conditions , the fair values of the outstanding borrowings under the receivables facility reasonably approximated the carrying values of $ 110 million and $ 100 million at december 31 , 2018 and december 31 , 2017 , respectively .
        as of december 31 , 2018 and december 31 , 2017 , the fair values of the u.s .
        notes ( 2023 ) were approximately $ 574 million and $ 615 million , respectively , compared to a carrying value of $ 600 million at each date .
        as of december 31 , 2018 and december 31 , 2017 , the fair values of the euro notes ( 2024 ) were approximately $ 586 million and $ 658 million compared to carrying values of $ 573 million and $ 600 million , respectively .
        as of december 31 , 2018 , the fair value of the euro notes ( 2026/28 ) approximated the carrying value of $ 1.1 billion .
        the fair value measurements of the borrowings under our credit agreement and receivables facility are classified as level 2 within the fair value hierarchy since they are determined based upon significant inputs observable in the market , including interest rates on recent financing transactions with similar terms and maturities .
        we estimated the fair value by calculating the upfront cash payment a market participant would require at december 31 , 2018 to assume these obligations .
        the fair value of our u.s .
        notes ( 2023 ) is classified as level 1 within the fair value hierarchy since it is determined based upon observable market inputs including quoted market prices in an active market .
        the fair values of our euro notes ( 2024 ) and euro notes ( 2026/28 ) are determined based upon observable market inputs including quoted market prices in markets that are not active , and therefore are classified as level 2 within the fair value hierarchy .
        note 13 .
        commitments and contingencies operating leases we are obligated under noncancelable operating leases for corporate office space , warehouse and distribution facilities , trucks and certain equipment .
        the future minimum lease commitments under these leases at december 31 , 2018 are as follows ( in thousands ) : years ending december 31: .
        rental expense for operating leases was approximately $ 300 million , $ 247 million , and $ 212 million during the years ended december 31 , 2018 , 2017 and 2016 , respectively .
        we guarantee the residual values of the majority of our truck and equipment operating leases .
        """
    )

    expenses = extract_rental_expenses(scenario_text)
    pct_change = compute_percentage_change(expenses[2016], expenses[2017])

    # Round to nearest whole percent as in the expected answer
    answer = f"{round(pct_change)}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
