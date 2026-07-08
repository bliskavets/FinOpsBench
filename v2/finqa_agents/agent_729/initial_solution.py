import argparse
import re

SCENARIO = """
american tower corporation and subsidiaries notes to consolidated financial statements recognizing customer revenue , the company must assess the collectability of both the amounts billed and the portion recognized on a straight-line basis .
this assessment takes customer credit risk and business and industry conditions into consideration to ultimately determine the collectability of the amounts billed .
... (content truncated for brevity) ...

----
Table:

||2010|2009|2008|
|-|-|-|-|
|balance as of january 1,|$ 28520|$ 11482|$ 8850|
|current year increases|16219|26771|12059|
|recoveries and other|-22234 ( 22234 )|-9733 ( 9733 )|-9427 ( 9427 )|
|balance as of december 31,|$ 22505|$ 28520|$ 11482|
----
"""

def extract_balances(table_text: str):
    """Extract the year-end allowance balances for 2010 and 2009 from the markdown table."""
    # Locate the line that contains the year-end balances
    pattern_line = re.compile(r"\|\s*balance\s+as\s+of\s+december\s+31.*", re.IGNORECASE)
    match = pattern_line.search(table_text)
    if not match:
        raise ValueError("Could not find the 'balance as of december 31' row in the scenario text.")
    line = match.group(0)

    # The line is pipe-separated. Split and extract numeric values (with optional $ sign)
    parts = [p.strip() for p in line.split('|') if p.strip()]
    # Expected format after the first column: $ 2010_value | $ 2009_value | $ 2008_value
    numeric_pattern = re.compile(r"-?\d+")
    values = []
    for part in parts[1:4]:  # we only need the first three numeric columns (2010, 2009, 2008)
        num_match = numeric_pattern.search(part)
        if num_match:
            values.append(int(num_match.group(0)))
    if len(values) < 2:
        raise ValueError("Failed to parse numeric values for 2010 and 2009 balances.")
    balance_2010, balance_2009 = values[0], values[1]
    return balance_2010, balance_2009


def compute_percentage_change(new: int, old: int) -> float:
    """Compute the percentage change from old to new ( (new-old)/old * 100 )."""
    return (new - old) / old * 100


def main(output_path: str):
    balance_2010, balance_2009 = extract_balances(SCENARIO)
    pct_change = compute_percentage_change(balance_2010, balance_2009)
    # Format to one decimal place, include sign if negative
    answer = f"{pct_change:.1f}%"
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage change in allowance balance from 2009 to 2010.")
    parser.add_argument("--output", required=True, help="Path to the output file that will contain the answer.")
    args = parser.parse_args()
    main(args.output)