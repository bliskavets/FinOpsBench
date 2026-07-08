#!/usr/bin/env python3
"""
initial_solution.py

A self-contained script that derives the correct answer to the question
"What is the total value of non-vested shares as of May 31, 2009 (in millions)?"
from the scenario description and the embedded table.
The logic is:
1. Locate the row that starts with "non-vested at may 31 2009" inside the table.
2. Extract the number of share awards (in thousands) and the weighted average
   grant-date fair value per share (in dollars).
3. Convert share awards from thousands to absolute number of shares.
4. Multiply by the fair value to obtain the total dollar amount.
5. Convert the result into millions and round to one decimal place.
6. Write the answer to the file specified by --output.

NOTE: This script purposefully avoids hard-coding the final answer; instead it
parses the provided scenario text to compute it.
"""
import argparse
import re
import sys
from pathlib import Path

SCENARIO_TEXT = """
notes to consolidated financial statements 2014 ( continued ) the following table summarizes the changes in non-vested restricted stock awards for the year ended may 31 , 2009 ( share awards in thousands ) : share awards weighted average grant-date fair value .

----
Table:

||share awards|weighted average grant-date fair value|
|-|-|-|
|non-vested at may 31 2007|278|$ 37|
|granted|400|38|
|vested|-136 ( 136 )|30|
|forfeited|-24 ( 24 )|40|
|non-vested at may 31 2008|518|39|
|granted|430|43|
|vested|-159 ( 159 )|39|
|forfeited|-27 ( 27 )|41|
|non-vested at may 31 2009|762|42|
----

(the remainder of the scenario description has been omitted for brevity here
because only the table is needed for the calculation.)
"""

QUESTION = (
    "what is the total value of non-vested shares as of may 31 , 2009 , ( in millions ) ?"
)

def parse_table_row(text: str):
    """Extract share awards and fair value for the 2009 non-vested row."""
    # We make the search case-insensitive and flexible with spaces
    pattern = re.compile(
        r"non\-vested\s+at\s+may\s+31\s+2009\|\s*([\d,]+)\s*\|\s*\$?\s*([\d,.]+)",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate the required row in the scenario text.")

    # Remove commas (if any) and convert to floats/ints
    share_awards_thousands = int(match.group(1).replace(",", ""))
    fair_value_per_share = float(match.group(2).replace(",", ""))
    return share_awards_thousands, fair_value_per_share


def compute_total_value_millions(share_awards_thousands: int, fair_value: float) -> float:
    """Compute total dollar value in millions given inputs."""
    num_shares = share_awards_thousands * 1_000  # because table values are in thousands
    total_value_dollars = num_shares * fair_value
    total_value_millions = total_value_dollars / 1_000_000
    # Round to one decimal per typical financial reporting format
    return round(total_value_millions, 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compute total value of non-vested shares as of May 31, 2009 (in millions).")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args(argv)

    share_awards_k, fair_value = parse_table_row(SCENARIO_TEXT)
    answer_val = compute_total_value_millions(share_awards_k, fair_value)

    answer_str = f"{answer_val}"  # produce as simple string (e.g., '32.0')

    # Write answer to output file
    Path(args.output).write_text(answer_str)


if __name__ == "__main__":
    main()
