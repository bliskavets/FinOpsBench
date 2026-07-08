import argparse
import re
import json
from typing import Tuple

def extract_cash_flow_values(text: str) -> Tuple[float, float]:
    """Parse the scenario description to find the values of
    cash flows from operating activities for 2007 and 2006.
    Returns (value_2007, value_2006)."""
    # Find the table section first (between 'Table:' and the closing '----')
    table_match = re.search(r"Table:\s*(.*?)----", text, re.S)
    if not table_match:
        raise ValueError("Table not found in scenario description.")
    table_text = table_match.group(1)

    # Each row is separated by a newline. We'll iterate over them and
    # look for the 'cash flows from operating activities' row.
    value_2007 = value_2006 = None
    for line in table_text.splitlines():
        # Remove leading/trailing spaces and pipes
        cleaned = line.strip().strip('|')
        # Split columns on '|'
        cols = [c.strip() for c in cleaned.split('|')]
        if not cols:
            continue
        # Identify the correct row (case-insensitive match on text before first column)
        if re.match(r"cash flows from operating activities", cols[0], re.I):
            # Expect format like ['$ 673.0', '$ 401.4', '$ 558.8']
            try:
                value_2007 = float(cols[1].replace('$', '').replace(',', '').strip())
                value_2006 = float(cols[2].replace('$', '').replace(',', '').strip())
            except Exception as e:
                raise ValueError(f"Unable to parse numeric values from row: {cols}") from e
            break

    if value_2007 is None or value_2006 is None:
        raise ValueError("Required cash flow values not found in table.")

    return value_2007, value_2006


def percentage_change(new: float, old: float) -> float:
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in cash flows from operating activities from 2006 to 2007.")
    parser.add_argument('--output', required=True, help='Path to write the answer.')
    args = parser.parse_args()

    # Scenario description (including the table). In a real setup this would be read from a file;
    # here we embed it so that the script is self-contained.
    scenario_description = """
page 30 of 94 are included in capital spending amounts .
another example is the company 2019s decision in 2007 to contribute an additional $ 44.5 million ( $ 27.3 million ) to its pension plans as part of its overall debt reduction plan .
based on this , our consolidated free cash flow is summarized as follows: .

----
Table:

|( $ in millions )|2007|2006|2005|
|-|-|-|-|
|cash flows from operating activities|$ 673.0|$ 401.4|$ 558.8|
|incremental pension funding net of tax|27.3|2013|2013|
|capital spending|-308.5 ( 308.5 )|-279.6 ( 279.6 )|-291.7 ( 291.7 )|
|proceeds for replacement of fire-damaged assets|48.6|61.3|2013|
|free cash flow|$ 440.4|$ 183.1|$ 267.1|
----

based on information currently available , we estimate cash flows from operating activities for 2008 to be approximately $ 650 million , capital spending to be approximately $ 350 million and free cash flow to be in the $ 300 million range .
capital spending of $ 259.9 million ( net of $ 48.6 million in insurance recoveries ) in 2007 was below depreciation and amortization expense of $ 281 million .
we continue to invest capital in our best performing operations , including projects to increase custom can capabilities , improve beverage can and end making productivity and add more beverage can capacity in europe , as well as expenditures in the aerospace and technologies segment .
    """

    val_2007, val_2006 = extract_cash_flow_values(scenario_description)
    pct_change = round(percentage_change(val_2007, val_2006), 1)  # one decimal place as in expected answer

    answer = f"{pct_change}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()