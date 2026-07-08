import argparse, re, json, sys, math

def clean_number(num_str: str) -> float:
    """Convert a string like '$ 34', '( 16 )', '45', '-5 ( 5 )' to float"""
    # Remove dollar signs and commas
    s = num_str.replace('$', '').replace(',', '').strip()
    # Remove surrounding parentheses that indicate negative numbers
    # also handle express like "-5 ( 5 )" which appears in scenario – pick the first numeric token
    # Split by space, keep first token that looks like a number or parentheses number
    tokens = re.split(r"\s+", s)
    # Flatten tokens such as '-5', '(5)', '5', '16', etc.
    for tok in tokens:
        if re.match(r'[\(\-]?\d+\.?\d*', tok):
            candidate = tok
            break
    else:
        candidate = s  # fallback
    # Handle parentheses negative
    if candidate.startswith('(') and candidate.endswith(')'):
        candidate = '-' + candidate[1:-1]
    try:
        return float(candidate)
    except ValueError:
        # In unexpected format—return 0 so we fail gracefully
        return 0.0


def extract_table_values(text: str):
    """Extract numeric values for interest income and total for 2010 from the markdown-like table."""
    interest_2010 = None
    total_2010 = None

    for line in text.splitlines():
        if '|' not in line:
            continue
        # Remove leading / trailing backticks etc.
        row = line.strip('`').strip()
        parts = [p.strip() for p in row.split('|') if p.strip() != '']
        if len(parts) < 2:
            continue
        # Detect interest income row
        if parts[0].lower().startswith('interest income'):
            interest_2010 = clean_number(parts[1])
        # Detect total row – need exact match to avoid accidental capture
        if parts[0].lower() == 'total':
            total_2010 = clean_number(parts[1])
        if interest_2010 is not None and total_2010 is not None:
            break

    return interest_2010, total_2010


def calculate_percentage(interest: float, total: float) -> str:
    if total == 0:
        raise ValueError("Total value for 2010 is zero; cannot compute percentage.")
    pct = interest / total * 100
    # Round to one decimal place as in the expected answer
    pct_rounded = round(pct, 1)
    # Format with one decimal and a trailing percent sign
    return f"{pct_rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Compute interest income as percent of other income for 2010.")
    parser.add_argument('--output', required=True, help='Path to output file where the answer will be written.')
    args = parser.parse_args()

    # Scenario text hard-coded because only initial solution needs it.
    scenario_text = """
notes to the consolidated financial statements related to the change in the unrealized gain ( loss ) on derivatives for the years ended december 31 , 2010 , 2009 and 2008 was $ 1 million , $ ( 16 ) million and $ 30 million , respectively .
... (text truncated for brevity in this snippet) ...
----
Table:

|( millions )|2010|2009|2008|
|-|-|-|-|
|interest income|$ 34|$ 28|$ 26|
|royalty income|58|45|52|
|share of net earnings ( loss ) of equity affiliates ( see note 6 )|45|-5 ( 5 )|3|
|gain on sale of assets|8|36|23|
|other|69|74|61|
|total|$ 214|$ 178|$ 165|
----
    """

    interest_2010, total_2010 = extract_table_values(scenario_text)

    if interest_2010 is None or total_2010 is None:
        raise ValueError("Could not extract necessary values from the scenario text.")

    answer = calculate_percentage(interest_2010, total_2010)

    # Write the answer to the specified output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()