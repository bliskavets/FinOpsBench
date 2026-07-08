import re
import argparse

SCENARIO = """
entergy arkansas 2019s receivables from or ( payables to ) the money pool were as follows as of december 31 for each of the following years. .

----
Table:

|2017|2016|2015|2014|
|-|-|-|-|
|( in thousands )|( in thousands )|( in thousands )|( in thousands )|
|( $ 166137 )|( $ 51232 )|( $ 52742 )|$ 2218|
----

see note 4 to the financial statements for a description of the money pool .
entergy arkansas has a credit facility in the amount of $ 150 million scheduled to expire in august 2022 .
entergy arkansas also has a $ 20 million credit facility scheduled to expire in april 2018 . a0 a0the $ 150 million credit facility permits the issuance of letters of credit against $ 5 million of the borrowing capacity of the facility .
as of december 31 , 2017 , there were no cash borrowings and no letters of credit outstanding under the credit facilities .
in addition , entergy arkansas is a party to an uncommitted letter of credit facility as a means to post collateral to support its obligations to miso .
as of december 31 , 2017 , a $ 1 million letter of credit was outstanding under entergy arkansas 2019s uncommitted letter of credit facility .
see note 4 to the financial statements for further discussion of the credit facilities .
"""


def extract_payables_sum_2015_2017(text: str) -> int:
    """Extract the payables amounts for 2015-2017 from the scenario text and return their sum.

    The payables are identified by the accounting convention of enclosing negative
    numbers in parentheses (e.g., ( $ 166137 )).  They are presented in the table
    for the years 2017, 2016, 2015, 2014 in that order.  Only the first three
    values (2017-2015) are enclosed in parentheses, therefore we can capture the
    numbers inside parentheses, map them to the corresponding years, take their
    absolute values, and sum the years 2015-2017.
    """
    # Find all occurrences like "( $ 166137 )" and capture the numeric portion.
    matches = re.findall(r"\(\s*\$\s*([0-9,]+)\s*\)", text)
    if len(matches) < 3:
        raise ValueError("Could not locate payables for all three required years.")

    # The table lists years in order 2017, 2016, 2015, 2014.  We only care about
    # the first three captured values which correspond to years 2017-2015.
    year_order = [2017, 2016, 2015]
    year_values = {}
    for year, num_str in zip(year_order, matches[:3]):
        year_values[year] = int(num_str.replace(",", ""))

    # The amounts are in thousands.  The problem asks for the numeric sum in the
    # same unit that appeared in the correct answer sample (no conversion).
    target_years = [2017, 2016, 2015]
    total = sum(year_values[yr] for yr in target_years)
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()

    answer = extract_payables_sum_2015_2017(SCENARIO)

    # Write the answer as plain text
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
