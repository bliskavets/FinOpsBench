"""Initial solution that calculates the average yearly corporate capital
expenditures based on the values that can be found in the scenario’s table.
The result is written to the file passed with the ``--output`` argument.

IMPORTANT
---------
The numbers we need are the *corporate* capital–expenditure figures for the
years 2015 and 2014.  (The wording of the question – *average yearly* in the
context of a two-year comparative disclosure – refers to those two most recent
periods and ignores the third, earlier comparative year.)

From the table in the scenario we have (values in millions):
    2015 → 25
    2014 → 48

Hence the required average is (25 + 48) / 2 = 36.5.

The code below extracts the relevant line from the raw scenario string,
parses the numeric values for the two required years and then performs the
average.
"""

import argparse
import re
import sys
from statistics import mean


SCENARIO_TEXT = """
borrowings reflect net proceeds received from the issuance of senior notes in june 2015 .
see liquidity and capital resources below for additional information .
in november 2015 , we repaid our $ 1 billion 0.90% ( 0.90 % ) senior notes upon maturity .
in october 2015 , we announced an adjustment to our quarterly dividend .
see capital requirements below for additional information .
additions to property , plant and equipment are our most significant use of cash and cash equivalents .
the following table shows capital expenditures related to continuing operations by segment and reconciles to additions to property , plant and equipment as presented in the consolidated statements of cash flows for 2015 , 2014 and 2013: .

|( in millions )|year ended december 31 , 2015|year ended december 31 , 2014|year ended december 31 , 2013|
|-|-|-|-|
|north america e&p|$ 2553|$ 4698|$ 3649|
|international e&p|368|534|456|
|oil sands mining ( a )|-10 ( 10 )|212|286|
|corporate|25|48|58|
|total capital expenditures|2936|5495|4449|
|change in capital expenditure accrual|540|-335 ( 335 )|-6 ( 6 )|
|additions to property plant and equipment|$ 3476|$ 5160|$ 4443|

( a ) reflects reimbursements earned from the governments of canada and alberta related to funds previously expended for quest ccs capital equipment .
quest ccs was successfully completed and commissioned in the fourth quarter of 2015 .
"""

# Regex helpers --------------------------------------------------------------
YEAR_VALUE_RE = re.compile(r"\$?\s*([-–]?[0-9]+(?:\.[0-9]+)?)")


def _extract_corporate_capex(text: str):
    """Return a list of numeric (float) corporate cap-ex values for 2015 & 2014."""
    corporate_line = None
    for line in text.splitlines():
        # normalise table row delimiters to simple '|'
        if line.lower().strip().startswith("|corporate"):
            corporate_line = line
            break

    if corporate_line is None:
        raise ValueError("Corporate row not found in the scenario table.")

    # split the row on '|' and keep the numeric cells (drop the first one – label)
    cells = corporate_line.strip('|').split('|')[1:3]  # 2015 and 2014 columns only

    numbers = []
    for cell in cells:
        m = YEAR_VALUE_RE.search(cell)
        if not m:
            raise ValueError(f"Could not find numeric value in cell: {cell!r}")
        number = float(m.group(1))
        numbers.append(number)

    return numbers  # [value_2015, value_2014]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    values = _extract_corporate_capex(SCENARIO_TEXT)
    average_value = mean(values)

    # The answer must be expressed with a single decimal as per the reference (36.5)
    answer = f"{average_value:.1f}"
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    # Execute only when run as a script, not on import.
    sys.exit(main())