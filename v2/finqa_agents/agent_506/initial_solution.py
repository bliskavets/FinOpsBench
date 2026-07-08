import argparse
import re
import sys

SCENARIO_DESCRIPTION = """
remitted to the u.s .
due to foreign tax credits and exclusions that may become available at the time of remittance .
at december 31 , 2010 , aon had domestic federal operating loss carryforwards of $ 56 million that will expire at various dates from 2011 to 2024 , state operating loss carryforwards of $ 610 million that will expire at various dates from 2011 to 2031 , and foreign operating and capital loss carryforwards of $ 720 million and $ 251 million , respectively , nearly all of which are subject to indefinite carryforward .
unrecognized tax provisions the following is a reconciliation of the company 2019s beginning and ending amount of unrecognized tax benefits ( in millions ) : .

as of december 31 , 2010 , $ 85 million of unrecognized tax benefits would impact the effective tax rate if recognized .
aon does not expect the unrecognized tax positions to change significantly over the next twelve months , except for a potential reduction of unrecognized tax benefits in the range of $ 10-$ 15 million relating to anticipated audit settlements .
"""

TABLE_TEXT = """
||2010|2009|
|-|-|-|
|balance at january 1|$ 77|$ 86|
|additions based on tax positions related to the current year|7|2|
|additions for tax positions of prior years|4|5|
|reductions for tax positions of prior years|-7 ( 7 )|-11 ( 11 )|
|settlements|-1 ( 1 )|-10 ( 10 )|
|lapse of statute of limitations|-5 ( 5 )|-3 ( 3 )|
|acquisitions|26|6|
|foreign currency translation|-1 ( 1 )|2|
|balance at december 31|$ 100|$ 77|
"""

def extract_amount_impact(description: str) -> float:
    """Extract the dollar amount of unrecognized tax benefits that would impact the effective tax rate."""
    # Regex to capture something like "$ 85 million" or "$85 million"
    match = re.search(r"\$\s*([\d,]+)\s+million.*impact the effective tax rate", description, re.IGNORECASE | re.DOTALL)
    if not match:
        raise ValueError("Could not find impact amount in scenario description")
    amount = float(match.group(1).replace(',', ''))
    return amount

def extract_total_unrecognized(table_text: str) -> float:
    """Extract the total balance of unrecognized tax benefits at December 31, 2010 from the markdown-like table."""
    # Find the line that starts with |balance at december 31|
    for line in table_text.splitlines():
        if line.lower().startswith('|balance at december 31'):
            # The pattern is |balance at december 31|$ 100|$ 77|
            parts = line.strip('|').split('|')
            if len(parts) < 3:
                continue
            value_2010 = parts[1].strip()
            # Remove dollar sign and any commas
            value_2010_clean = re.sub(r'[^\d.]', '', value_2010)
            return float(value_2010_clean)
    raise ValueError("Could not find December 31, 2010 balance in table")

def compute_percentage(impact: float, total: float) -> float:
    return (impact / total) * 100.0 if total else 0.0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file path')
    args = parser.parse_args()

    impact_amount = extract_amount_impact(SCENARIO_DESCRIPTION)
    total_unrecognized = extract_total_unrecognized(TABLE_TEXT)
    percentage = compute_percentage(impact_amount, total_unrecognized)

    # Format as integer percentage without decimal if remainder is 0
    if percentage.is_integer():
        answer_str = f"{int(percentage)}%"
    else:
        answer_str = f"{percentage:.2f}%"

    with open(args.output, 'w') as f:
        f.write(answer_str)

if __name__ == '__main__':
    main()
