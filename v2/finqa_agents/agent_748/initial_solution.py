import argparse
import json

# The scenario description and table are embedded as multiline strings. In a real setting
# they could be read from a file or another source, but for the purpose of the synthetic
# environment we hard-code them here so that the script reasons over the content instead of
# just printing the answer.

SCENARIO_TABLE = """
|2004|high|low|
|-|-|-|
|quarter ended march 31|$ 13.12|$ 9.89|
|quarter ended june 30|16.00|11.13|
|quarter ended september 30|15.85|13.10|
|quarter ended december 31|18.75|15.19|
|2003|high|low|
|quarter ended march 31|$ 5.94|$ 3.55|
|quarter ended june 30|9.90|5.41|
|quarter ended september 30|11.74|8.73|
|quarter ended december 31|12.00|9.59|
"""

SCENARIO_TEXT = """
… on march 18 , 2005 , the closing price of our class a common stock was $ 18.79 per share …
"""


def extract_low_price_dec_2004(table_markdown: str) -> float:
    """Parse the markdown table and return the LOW price for the quarter ended December 31, 2004."""
    lines = [ln.strip() for ln in table_markdown.strip().split("\n") if ln.strip()]
    # We look for the row that contains "quarter ended december 31" AND is still in the 2004 block.
    # After the header row, the table lists the 2004 quarters, then it has a row that just says "|2003|high|low|".
    in_2004_section = True
    for line in lines:
        # detect switch to 2003 section
        if line.lower().startswith("|2003"):
            in_2004_section = False
        if in_2004_section and "quarter ended december 31" in line.lower():
            # Split the markdown row on '|' and strip the cells
            cells = [c.strip() for c in line.split('|') if c.strip()]
            # cells expected: ['quarter ended december 31', '18.75', '15.19'] (dollar signs may be present)
            if len(cells) >= 3:
                low_raw = cells[2]
                # Remove any leading $ and commas and whitespace
                low_clean = low_raw.replace('$', '').replace(',', '').strip()
                return float(low_clean)
    raise ValueError("Could not find 2004 Q4 low price in table")


def extract_closing_price_mar_18_2005(text: str) -> float:
    """Extract closing price on March 18, 2005 from the scenario narrative."""
    # We look for a pattern like "$ 18.79" or "$18.79" preceding the word "per share"
    import re
    pattern = re.compile(r'\$\s?(\d+\.\d{1,2})\s+per share', re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Closing price not found in scenario text")
    return float(match.group(1))


def compute_growth_rate(start_price: float, end_price: float) -> float:
    """Compute percentage growth rate rounded to one decimal place."""
    rate = (end_price - start_price) / start_price * 100
    return round(rate, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    low_dec_2004 = extract_low_price_dec_2004(SCENARIO_TABLE)
    closing_mar_18_2005 = extract_closing_price_mar_18_2005(SCENARIO_TEXT)
    growth_rate = compute_growth_rate(low_dec_2004, closing_mar_18_2005)

    answer = f"{growth_rate}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()
