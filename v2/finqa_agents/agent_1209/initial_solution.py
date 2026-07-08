import argparse
import re
from decimal import Decimal, ROUND_HALF_UP

def extract_table_values(text):
    """Extract year and amount from markdown table in the scenario description."""
    # Find all rows that look like |something|something|
    pattern = re.compile(r"\|([^|]+)\|\s*\$?\s*([\d,]+)\|")
    matches = pattern.findall(text)
    values = {}
    for year, amount in matches:
        # clean and convert amount to int
        clean_amount = int(amount.replace(',', ''))
        values[year.strip().lower()] = clean_amount
    return values


def calculate_percentage(values):
    """Return the percentage of 2007 receipts over total as a formatted string."""
    year_key = '2007'
    total_key = 'total'
    if year_key not in values or total_key not in values:
        raise ValueError("Required keys not found in the extracted values")

    year_amount = values[year_key]
    total_amount = values[total_key]
    if total_amount == 0:
        raise ZeroDivisionError("Total amount cannot be zero")

    pct = (Decimal(year_amount) / Decimal(total_amount)) * Decimal(100)
    # Round to one decimal place like 15.3%
    pct = pct.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    scenario_text = """
american tower corporation and subsidiaries notes to consolidated financial statements 2014 ( continued ) future minimum rental receipts expected from customers under non-cancelable operating lease agreements in effect at december 31 , 2006 are as follows ( in thousands ) : year ending december 31 .

----
Table:

|2007|$ 1131677|
|-|-|
|2008|1127051|
|2009|1091778|
|2010|959828|
|2011|769028|
|thereafter|2305040|
|total|$ 7384402|
----

legal and governmental proceedings related to review of stock option granting practices and related accounting 2014on may 18 , 2006 , the company received a letter of informal inquiry from the sec division of enforcement requesting documents related to company stock option grants and stock option practices .
    """

    values = extract_table_values(scenario_text)
    answer = calculate_percentage(values)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()