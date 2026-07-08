import argparse, re, statistics, sys, os

def extract_operating_margins(table_markdown: str):
    """Parse the markdown table and return a dict year->margin as float"""
    margins = {}
    lines = [l.strip() for l in table_markdown.splitlines() if l.strip()]
    # find the line that starts with operating profit row indicator
    for line in lines:
        # remove leading | if exists
        if line.lower().startswith('|operating margins') or line.lower().startswith('operating margins'):
            # split by '|'
            parts = [p.strip() for p in line.strip('|').split('|')]
            # Expected format: ['', 'operating margins', '10.8% ...', '11.1% ...', '11.4% ...'] or without leading blank
            # Identify margins for 2015, 2014, 2013
            # find numbers in each cell
            for idx, year in enumerate([2015, 2014, 2013], start=2 if len(parts)==5 else 1):
                if idx >= len(parts):
                    continue
                cell = parts[idx]
                # find first number (possibly with decimal)
                m = re.search(r"(\d+\.\d+|\d+)", cell)
                if m:
                    margins[year] = float(m.group(1))
            break
    return margins

def compute_average_margin(margins, years):
    values = [margins[y] for y in years if y in margins]
    if not values:
        raise ValueError("No margin data for specified years")
    return statistics.mean(values)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The markdown table extracted from the scenario description.
    table_markdown = """
    ||2015|2014|2013|
    |-|-|-|-|
    |net sales|$ 15570|$ 14920|$ 14123|
    |operating profit|1681|1649|1612|
    |operating margins|10.8% ( 10.8 % )|11.1% ( 11.1 % )|11.4% ( 11.4 % )|
    |backlog at year-end|$ 31800|$ 27600|$ 28000|
    """

    margins = extract_operating_margins(table_markdown)
    avg_margin = compute_average_margin(margins, [2013, 2014, 2015])

    # Round to one decimal place like 11.1 and add %
    answer = f"{avg_margin:.1f}%"

    # write answer
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
