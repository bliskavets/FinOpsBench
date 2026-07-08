import argparse
import re

# Scenario description including table (as provided)
SCENARIO = """
2016 compared with 2015 net gains on investments of $ 57 million in 2016 decreased $ 52 million from 2015 due to lower net gains in 2016 .
net gains on investments in 2015 included a $ 40 million gain related to the bkca acquisition and a $ 35 million unrealized gain on a private equity investment .
interest and dividend income increased $ 14 million from 2015 primarily due to higher dividend income in 2016 .
2015 compared with 2014 net gains on investments of $ 109 million in 2015 decreased $ 45 million from 2014 due to lower net gains in 2015 .
net gains on investments in 2015 included a $ 40 million gain related to the bkca acquisition and a $ 35 million unrealized gain on a private equity investment .
net gains on investments in 2014 included the positive impact of the monetization of a nonstrategic , opportunistic private equity investment .
interest expense decreased $ 28 million from 2014 primarily due to repayments of long-term borrowings in the fourth quarter of 2014 .
income tax expense .

----
Table:

|( in millions )|gaap 2016|gaap 2015|gaap 2014|gaap 2016|gaap 2015|2014|
|-|-|-|-|-|-|-|
|operating income ( 1 )|$ 4570|$ 4664|$ 4474|$ 4674|$ 4695|$ 4563|
|total nonoperating income ( expense ) ( 1 ) ( 2 )|-108 ( 108 )|-69 ( 69 )|-49 ( 49 )|-108 ( 108 )|-70 ( 70 )|-56 ( 56 )|
|income before income taxes ( 2 )|$ 4462|$ 4595|$ 4425|$ 4566|$ 4625|$ 4507|
|income tax expense|$ 1290|$ 1250|$ 1131|$ 1352|$ 1312|$ 1197|
|effective tax rate|28.9% ( 28.9 % )|27.2% ( 27.2 % )|25.6% ( 25.6 % )|29.6% ( 29.6 % )|28.4% ( 28.4 % )|26.6% ( 26.6 % )|
----

( 1 ) see non-gaap financial measures for further information on and reconciliation of as adjusted items .
( 2 ) net of net income ( loss ) attributable to nci .
... (truncated for brevity in this script) ...
"""

def extract_effective_tax_rates(table_text: str):
    """Extract GAAP effective tax rates for 2016 and 2015 from markdown table text.
    Returns tuple (rate_2016, rate_2015) as floats.
    """
    # Look for the table row that contains the words "effective tax rate"
    row = None
    for line in table_text.splitlines():
        if "effective tax rate" in line.lower():
            row = line
            break
    if row is None:
        raise ValueError("Effective tax rate row not found in scenario text")

    # Extract all percentage values from the row
    # pattern matches numbers like 28.9 or 27.2 followed by %
    percentages = re.findall(r"(\d+\.\d+)\s*%", row)
    if len(percentages) < 2:
        raise ValueError("Could not find enough percentage values in effective tax rate row")

    # According to the provided table structure, the first percentage is GAAP 2016, second is GAAP 2015
    rate_2016 = float(percentages[0])
    rate_2015 = float(percentages[1])
    return rate_2016, rate_2015

def calculate_percent_change(rate_2016: float, rate_2015: float) -> str:
    """Return the absolute percentage point change from 2015 to 2016 formatted as a string with a percent sign."""
    diff = rate_2016 - rate_2015
    # Round to one decimal place because the inputs have one decimal
    diff_rounded = round(diff, 1)
    return f"{diff_rounded}%"


def main(output_path: str):
    rate_2016, rate_2015 = extract_effective_tax_rates(SCENARIO)
    answer = calculate_percent_change(rate_2016, rate_2015)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    main(args.output)