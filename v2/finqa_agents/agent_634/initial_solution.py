import argparse
import re
import json

SCENARIO_TEXT = """
visa inc .
notes to consolidated financial statements 2014 ( continued ) september 30 , 2013 market condition is based on the company 2019s total shareholder return ranked against that of other companies that are included in the standard & poor 2019s 500 index .
the fair value of the performance- based shares , incorporating the market condition , is estimated on the grant date using a monte carlo simulation model .
the grant-date fair value of performance-based shares in fiscal 2013 , 2012 and 2011 was $ 164.14 , $ 97.84 and $ 85.05 per share , respectively .
earned performance shares granted in fiscal 2013 and 2012 vest approximately three years from the initial grant date .
earned performance shares granted in fiscal 2011 vest in two equal installments approximately two and three years from their respective grant dates .
all performance awards are subject to earlier vesting in full under certain conditions .
compensation cost for performance-based shares is initially estimated based on target performance .
it is recorded net of estimated forfeitures and adjusted as appropriate throughout the performance period .
at september 30 , 2013 , there was $ 15 million of total unrecognized compensation cost related to unvested performance-based shares , which is expected to be recognized over a weighted-average period of approximately 1.0 years .
note 17 2014commitments and contingencies commitments .
the company leases certain premises and equipment throughout the world with varying expiration dates .
the company incurred total rent expense of $ 94 million , $ 89 million and $ 76 million in fiscal 2013 , 2012 and 2011 , respectively .
future minimum payments on leases , and marketing and sponsorship agreements per fiscal year , at september 30 , 2013 , are as follows: .

----
Table:

|( in millions )|2014|2015|2016|2017|2018|thereafter|total|
|-|-|-|-|-|-|-|-|
|operating leases|$ 100|$ 77|$ 43|$ 35|$ 20|$ 82|$ 357|
|marketing and sponsorships|116|117|61|54|54|178|580|
|total|$ 216|$ 194|$ 104|$ 89|$ 74|$ 260|$ 937|
----
"""


def extract_rent_expenses(text: str):
    """Extract the three rent expense values for 2013, 2012, 2011 from the scenario text."""
    # Regex will capture numbers like 94, 89, 76 in the stated sentence
    pattern = re.compile(
        r"total\s+rent\s+expense\s+of\s+\$\s*(\d+)\s+million\s*,\s*\$\s*(\d+)\s+million\s+and\s+\$\s*(\d+)\s+million\s+in\s+fiscal\s+2013\s*,\s*2012\s+and\s+2011",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find rent expense information in the scenario text.")
    # Return as list of ints in order 2013, 2012, 2011
    return [int(match.group(i)) for i in range(1, 4)]


def compute_average(values):
    return sum(values) / len(values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    rent_expenses = extract_rent_expenses(SCENARIO_TEXT)
    avg_rent = compute_average(rent_expenses)

    # Format to one decimal place as requested in the answer (e.g., 86.3)
    avg_formatted = round(avg_rent, 1)

    # Write answer as plain string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(avg_formatted))


if __name__ == "__main__":
    main()
