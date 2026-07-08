import argparse, re, sys, json, os

def extract_interest_income_2010(text: str) -> float:
    """Parse the 2010 interest income figure from the markdown like table."""
    # find the row starting with "interest income"
    pattern_row = re.compile(r"interest income\s*\|([^\n]+)", re.IGNORECASE)
    m = pattern_row.search(text)
    if not m:
        raise ValueError("Interest income row not found in text")
    row_content = m.group(1)  # contents after first |
    # the first cell after the row name corresponds to 2010 column in provided table
    # split by '|'
    cells = [c.strip() for c in row_content.split('|')]
    if not cells:
        raise ValueError("Unable to split interest income row")
    cell_2010 = cells[0]
    # remove $ and commas and spaces and parentheses
    num_str = re.sub(r"[^0-9\-]", "", cell_2010)
    if not num_str:
        raise ValueError("Interest income 2010 value not found")
    return float(num_str)

def extract_stock_based_comp_2010(text: str) -> float:
    """Parse the 2010 stock-based compensation cost from narrative."""
    # the narrative sentence contains: total stock-based compensation cost was $ 52 million , $ 34 million and $ 33 million in 2010 , 2009 and 2008 , respectively .
    # Capture first dollar number after that phrase
    pattern = re.compile(r"total stock-based compensation cost was\s*\$\s*([0-9\-\(\)]+)", re.IGNORECASE)
    m = pattern.search(text)
    if not m:
        raise ValueError("Stock-based compensation cost sentence not found")
    num_str = re.sub(r"[^0-9\-]", "", m.group(1))
    return float(num_str)


def main():
    parser = argparse.ArgumentParser(description="Compute whether interest income > stock-based compensation cost in 2010")
    parser.add_argument("--output", required=True, help="Output file to write the answer")
    args = parser.parse_args()

    # Full scenario text (as provided)
    scenario_text = r"""
notes to the consolidated financial statements related to the change in the unrealized gain ( loss ) on derivatives for the years ended december 31 , 2010 , 2009 and 2008 was $ 1 million , $ ( 16 ) million and $ 30 million , respectively .
19 .
employee savings plan ppg 2019s employee savings plan ( 201csavings plan 201d ) covers substantially all u.s .
employees .
...
|interest income|$ 34|$ 28|$ 26|
|royalty income|58|45|52|
|share of net earnings ( loss ) of equity affiliates ( see note 6 )|45|-5 ( 5 )|3|
|gain on sale of assets|8|36|23|
|other|69|74|61|
|total|$ 214|$ 178|$ 165|
----
...
 total stock-based compensation cost was $ 52 million , $ 34 million and $ 33 million in 2010 , 2009 and 2008 , respectively .
..."""

    interest_income_2010 = extract_interest_income_2010(scenario_text)
    stock_comp_2010 = extract_stock_based_comp_2010(scenario_text)

    answer = "yes" if interest_income_2010 > stock_comp_2010 else "no"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
