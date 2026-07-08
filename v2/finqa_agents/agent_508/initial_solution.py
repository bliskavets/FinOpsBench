import argparse
import re

TABLE = """
||12/31/04|12/31/05|12/31/06|12/31/07|12/31/08|12/31/09|
|-|-|-|-|-|-|-|
|united parcel service inc .|$ 100.00|$ 89.49|$ 91.06|$ 87.88|$ 70.48|$ 75.95|
|s&p 500 index|$ 100.00|$ 104.91|$ 121.48|$ 128.15|$ 80.74|$ 102.11|
|dow jones transportation average|$ 100.00|$ 111.65|$ 122.61|$ 124.35|$ 97.72|$ 115.88|
"""


def parse_table(table_str):
    """Parse the markdown-like table into a dict mapping row label to list of yearly values."""
    # Split lines, ignore header lines starting with || or |-
    lines = [l.strip() for l in table_str.strip().splitlines() if l.strip()]
    # We know first two lines are header and separator; skip them
    data_lines = [l for l in lines if not l.startswith("||") and not l.startswith("|-|")]
    table = {}
    for line in data_lines:
        # Remove surrounding pipes and split by '|'
        line_clean = line.strip('|')
        parts = [p.strip() for p in line_clean.split('|') if p.strip()]
        label = parts[0].lower()
        # Extract numeric value from each monetary string
        values = []
        for cell in parts[1:]:
            match = re.search(r"([0-9]+\.[0-9]+)", cell.replace(',', ''))
            if match:
                values.append(float(match.group(1)))
            else:
                values.append(None)
        table[label] = values
    return table


def compute_roi(initial, final):
    return (final - initial) / initial * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table = parse_table(TABLE)

    # Positions of dates based on header order
    # Headers: 12/31/04, 12/31/05, 12/31/06, 12/31/07, 12/31/08, 12/31/09
    date_to_index = {
        '12/31/04': 0,
        '12/31/05': 1,
        '12/31/06': 2,
        '12/31/07': 3,
        '12/31/08': 4,
        '12/31/09': 5,
    }

    s_and_p_row_key = 's&p 500 index'
    s_and_p_values = table[s_and_p_row_key]

    initial_value = s_and_p_values[date_to_index['12/31/04']]
    final_value = s_and_p_values[date_to_index['12/31/06']]

    roi = compute_roi(initial_value, final_value)

    # Round to one decimal as in expected answer "21.5%"
    answer = f"{roi:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
