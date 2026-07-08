import argparse
import re

# Scenario description and table as provided (trimmed white spaces and newline consolidated)
SCENARIO = """
The target awards for the other named executive officers were set as follows : joseph f .
domino , ceo - entergy texas ( 50% ( 50 % ) ) ; hugh t .
mcdonald , ceo - entergy arkansas ( 50% ( 50 % ) ) ; haley fisackerly , ceo - entergy mississippi ( 40% ( 40 % ) ) ; william m .
mohl ( 60% ( 60 % ) ) , ceo - entergy gulf states and entergy louisiana ; charles l .
rice , jr .
( 40% ( 40 % ) ) , ceo - entergy new orleans and theodore h .
bunting , jr .
- principal accounting officer - the subsidiaries ( 60% ( 60 % ) ) .

----
Table:

||minimum|target|maximum|
|-|-|-|-|
|earnings per share ( $ )|$ 6.10|$ 6.60|$ 7.10|
|operating cash flow ( $ in billions )|$ 2.97|$ 3.35|$ 3.70|
----

operating cash flow ( $ in billions ) in january 2012 , after reviewing earnings per share and operating cash flow results against the performance objectives in the above table , the committee determined that entergy corporation had exceeded as reported earnings per share target of $ 6.60 by $ 0.95 in 2011 while falling short of the operating cash flow goal of $ 3.35 billion by $ 221 million in 2011 .
"""

def extract_target_operating_cash_flow(text: str) -> float:
    """Extract the target operating cash flow figure from the markdown-like table.
    Returns value in billions of dollars.
    """
    # Find the table row that starts with operating cash flow
    pattern_row = r"\|\s*operating cash flow.*?\n"
    match = re.search(pattern_row, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Operating cash flow row not found in scenario text")
    row_line = match.group(0)
    # Split the row by '|', keep numeric fields that look like $ number
    parts = [p.strip() for p in row_line.split('|') if p.strip()]
    # Expected order: description, minimum, target, maximum
    # After removing the description, the second numeric field is target
    numeric_values = []
    for p in parts[1:]:  # skip description
        num_match = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)", p)
        if num_match:
            numeric_values.append(float(num_match.group(1)))
    if len(numeric_values) < 2:
        raise ValueError("Could not parse numeric values in operating cash flow row")
    target_val = numeric_values[1]  # the 'target' column
    return target_val

def extract_shortfall(text: str) -> float:
    """Extract the shortfall amount (in millions) from the narrative sentence.
    Returns value in millions of dollars.
    """
    # regex for phrase 'falling short of the operating cash flow goal ... by $ 221 million'
    shortfall_pattern = r"falling short of the operating cash flow goal.*?by \$\s*([0-9]+(?:\.[0-9]+)?)\s*million"
    match = re.search(shortfall_pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Shortfall amount not found in scenario text")
    return float(match.group(1))

def compute_shortfall_percent(target_billion: float, shortfall_million: float) -> float:
    """Compute percent shortfall = shortfall/target * 100."""
    shortfall_billion = shortfall_million / 1000  # convert million -> billion
    percent = (shortfall_billion / target_billion) * 100
    return percent

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file to write the answer')
    args = parser.parse_args()

    target_billion = extract_target_operating_cash_flow(SCENARIO)
    shortfall_million = extract_shortfall(SCENARIO)
    percent_shortfall = compute_shortfall_percent(target_billion, shortfall_million)

    # Round to one decimal place as in the expected answer 6.6%
    answer = f"{percent_shortfall:.1f}%"

    # Write to output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()