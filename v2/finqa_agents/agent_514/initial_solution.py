import argparse, re, json, sys, os

def extract_pud_total(table_text: str) -> float:
    """Extract the PUD total for 31 Dec 2015 from the markdown table."""
    # split table into lines
    lines = [l.strip() for l in table_text.strip().split('\n') if l.strip()]
    # locate the header separator line (---)
    # assume format:
    # |proved undeveloped reserves as of december 31 2015|75|301|376|
    target_phrase = 'proved undeveloped reserves as of december 31 2015'
    for line in lines:
        if line.lower().startswith('|'+target_phrase):
            # remove leading and trailing |
            cells = [c.strip() for c in line.strip('|').split('|')]
            if len(cells) >= 4:
                total_cell = cells[3]
                # remove commas and parenthetical notes e.g., "376" or "376 (182)"
                total_clean = re.sub(r'[^0-9.+-]', '', total_cell)
                if total_clean:
                    return float(total_clean)
    raise ValueError('Could not find PUD total for 2015')

def extract_percentage(text:str) -> float:
    """Extract percentage that PUD represents of total proved reserves (17%)."""
    # look for pattern like "17% ( 17 % ) of total proved reserves" or "represents 17%".
    pattern = re.compile(r'represents\s+([0-9]+(?:\.[0-9]+)?)\s*%\s*\([^)]*\)\s*of\s+total\s+proved\s+reserves', re.IGNORECASE)
    m = pattern.search(text)
    if m:
        return float(m.group(1))
    # fallback: another pattern
    pattern2 = re.compile(r'represents\s+([0-9]+(?:\.[0-9]+)?)\s*%\s+of\s+total\s+proved\s+reserves', re.IGNORECASE)
    m = pattern2.search(text)
    if m:
        return float(m.group(1))
    raise ValueError('Could not find percentage value')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # Scenario description & table (the agent would have it, we embed for initial solution)
    scenario = """
proved undeveloped reserves decreased 45% ( 45 % ) from year-end 2014 to year-end 2015 , and the year-end 2015 balance represents 17% ( 17 % ) of total proved reserves .
"""

    table_text = """
| |u.s .|canada|total|
|-|-|-|-|
|proved undeveloped reserves as of december 31 2014|305|384|689|
|extensions and discoveries|13|11|24|
|revisions due to prices|-115 ( 115 )|80|-35 ( 35 )|
|revisions other than price|-40 ( 40 )|-80 ( 80 )|-120 ( 120 )|
|conversion to proved developed reserves|-88 ( 88 )|-94 ( 94 )|-182 ( 182 )|
|proved undeveloped reserves as of december 31 2015|75|301|376|
"""

    pud_total = extract_pud_total(table_text)
    perc = extract_percentage(scenario)

    total_proved_reserves = pud_total / (perc / 100.0)

    # Round to two decimal places like expected answer
    answer = round(total_proved_reserves, 2)

    # write answer
    with open(args.output, 'w') as f:
        f.write(str(answer))

if __name__ == '__main__':
    main()