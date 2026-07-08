import argparse, re, sys

SCENARIO_TEXT = r"""
note 12 2013 stock-based compensation during 2013 , 2012 , and 2011 , we recorded non-cash stock-based compensation expense totaling $ 189 million , $ 167 million , and $ 157 million , which is included as a component of other unallocated costs on our statements of earnings .
the net impact to earnings for the respective years was $ 122 million , $ 108 million , and $ 101 million .
as of december 31 , 2013 , we had $ 132 million of unrecognized compensation cost related to nonvested awards , which is expected to be recognized over a weighted average period of 1.5 years .
we received cash from the exercise of stock options totaling $ 827 million , $ 440 million , and $ 116 million during 2013 , 2012 , and 2011 .
in addition , our income tax liabilities for 2013 , 2012 , and 2011 were reduced by $ 158 million , $ 96 million , and $ 56 million due to recognized tax benefits on stock-based compensation arrangements .
stock-based compensation plans under plans approved by our stockholders , we are authorized to grant key employees stock-based incentive awards , including options to purchase common stock , stock appreciation rights , restricted stock units ( rsus ) , performance stock units ( psus ) , or other stock units .
...
----
Table:

||number of rsus ( in thousands )|weighted average grant-date fair value pershare|
|-|-|-|
|nonvested at december 31 2012|4822|$ 79.10|
|granted|1356|89.24|
|vested|-2093 ( 2093 )|79.26|
|forfeited|-226 ( 226 )|81.74|
|nonvested at december 31 2013|3859|$ 82.42|
----
"""


def extract_nonvested_numbers(text: str):
    """Extract the nonvested RSU counts for 2012 and 2013 from the table text."""
    # regex pattern to capture year and number
    pattern_2012 = re.compile(r"nonvested at december 31 2012\|([\-\d, ]+)\|")
    pattern_2013 = re.compile(r"nonvested at december 31 2013\|([\-\d, ]+)\|")

    match_2012 = pattern_2012.search(text.lower())
    match_2013 = pattern_2013.search(text.lower())

    if not match_2012 or not match_2013:
        raise ValueError("Could not find necessary data in the scenario text.")

    def clean_number(num_str: str) -> float:
        # Remove commas, spaces and potential parentheses
        num_str = num_str.strip().replace(',', '')
        # Some entries may include parenthesis for negatives, ensure to keep minus sign if exists
        return float(num_str)

    count_2012 = clean_number(match_2012.group(1))
    count_2013 = clean_number(match_2013.group(1))

    return count_2012, count_2013


def calculate_percentage_change(old: float, new: float) -> float:
    """Calculate percentage change from old to new value."""
    return ((new - old) / old) * 100.0


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in RSUs.")
    parser.add_argument('--output', required=True, help='Path to output file to write the answer.')
    args = parser.parse_args()

    count_2012, count_2013 = extract_nonvested_numbers(SCENARIO_TEXT)
    pct_change = calculate_percentage_change(count_2012, count_2013)

    # Round to nearest integer for presentation as in sample answer
    pct_change_rounded = int(round(pct_change))
    # Ensure We keep sign and format with percent symbol
    answer = f"{pct_change_rounded}%" if pct_change_rounded < 0 else f"+{pct_change_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
