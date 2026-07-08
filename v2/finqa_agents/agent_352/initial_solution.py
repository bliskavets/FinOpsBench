import argparse
import re
import sys

def extract_numbers(text):
    """Extract the three numbers that appear right after the phrase
    "percentage rents approximated" in the given text.  Return them as a list
    of integers in the order they appear.
    """
    # Locate the sentence fragment first to narrow the search window.
    keyword = "percentage rents approximated"
    idx = text.lower().find(keyword)
    if idx == -1:
        raise ValueError("Could not find the keyword in the text.")

    # Use a window of 150 characters after the keyword which is enough to
    # include the three figures and the years description.
    window = text[idx:idx + 150]

    # Find all occurrences of numbers that may include commas.
    numbers = re.findall(r"\$?\s*([0-9]{1,3}(?:,[0-9]{3})*)", window)
    if len(numbers) < 3:
        raise ValueError("Could not extract the three expected numbers.")

    # Convert to integers (strip commas first)
    ints = [int(num.replace(',', '')) for num in numbers[:3]]
    return ints  # [2011_value, 2010_value, 2009_value]


def main():
    parser = argparse.ArgumentParser(description="Compute the answer for the financial question.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    # The scenario text is embedded here exactly as provided (without the table
    # which is irrelevant for this specific question).
    scenario_text = (
        "vornado realty trust notes to consolidated financial statements ( continued ) 17 .\n"
        "leases as lessor : we lease space to tenants under operating leases .\n"
        "most of the leases provide for the payment of fixed base rentals payable monthly in advance .\n"
        "office building leases generally require the tenants to reimburse us for operating costs and real estate taxes above their base year costs .\n"
        "shopping center leases provide for pass-through to tenants the tenant 2019s share of real estate taxes , insurance and maintenance .\n"
        "shopping center leases also provide for the payment by the lessee of additional rent based on a percentage of the tenants 2019 sales .\n"
        "as of december 31 , 2011 , future base rental revenue under non-cancelable operating leases , excluding rents for leases with an original term of less than one year and rents resulting from the exercise of renewal options , is as follows : ( amounts in thousands ) year ending december 31: .\n"
        "these amounts do not include percentage rentals based on tenants 2019 sales .\n"
        "these percentage rents approximated $ 8482000 , $ 7912000 and $ 8394000 , for the years ended december 31 , 2011 , 2010 and 2009 , respectively .\n"
        "none of our tenants accounted for more than 10% ( 10 % ) of total revenues in any of the years ended december 31 , 2011 , 2010 and 2009 .\n"
        "former bradlees locations pursuant to a master agreement and guaranty , dated may 1 , 1992 , we are due $ 5000000 per annum of additional rent from stop & shop which was allocated to certain bradlees former locations .\n"
        "on december 31 , 2002 , prior to the expiration of the leases to which the additional rent was allocated , we reallocated this rent to other former bradlees leases also guaranteed by stop & shop .\n"
        "stop & shop is contesting our right to reallocate and claims that we are no longer entitled to the additional rent .\n"
        "on november 7 , 2011 , the court determined that we have a continuing right to allocate the annual rent to unexpired leases covered by the master agreement and guaranty and directed entry of a judgment in our favor ordering stop & shop to pay us the unpaid annual rent ( see note 20 2013 commitments and contingencies 2013 litigation ) .\n"
        "as of december 31 , 2011 , we have a $ 41983000 receivable from stop and shop. ."
    )

    # Extract the three percentage rent figures.
    rent_2011, rent_2010, _ = extract_numbers(scenario_text)

    # Compute the sum for years 2011 and 2010.
    total = rent_2011 + rent_2010  # The figures are already in dollars, not thousands.

    # Write the answer (as an integer) to the output file.
    with open(args.output, 'w') as f_out:
        f_out.write(str(total))


if __name__ == "__main__":
    main()
