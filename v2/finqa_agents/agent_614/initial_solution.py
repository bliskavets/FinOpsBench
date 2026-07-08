import argparse

# Scenario description and table embedded as multiline strings
SCENARIO_TABLE = """
||4/09|4/10|4/11|4/12|4/13|4/14|
|-|-|-|-|-|-|-|
|netapp inc .|$ 100.00|$ 189.45|$ 284.75|$ 212.19|$ 190.66|$ 197.58|
|nasdaq composite|100.00|144.63|170.44|182.57|202.25|253.22|
|s&p 500|100.00|138.84|162.75|170.49|199.29|240.02|
|s&p 500 information technology|100.00|143.49|162.37|186.06|189.18|236.12|
"""


def parse_table(raw: str):
    """Parse the markdown style table and return dict[row_name] -> dict[column] -> float"""
    lines = [l.strip() for l in raw.strip().splitlines() if l.strip()]
    # First line contains headers starting with empty cell (||4/09|4/10|...)
    header_parts = [h.strip().strip('|').strip() for h in lines[0].split('|') if h]
    # header_parts will be something like ['4/09', '4/10', ...]
    headers = header_parts

    data = {}
    # Skip 2nd line which is markdown separator (|-|-|-|...)
    for line in lines[2:]:
        parts = [p.strip().strip('|').strip() for p in line.split('|') if p]
        if not parts:
            continue
        row_name = parts[0].lower()  # normalize
        values = {}
        for idx, cell in enumerate(parts[1:]):
            cell_clean = cell.replace('$', '').replace(',', '').strip()
            try:
                value = float(cell_clean)
            except ValueError:
                continue  # skip non-numeric
            values[headers[idx]] = value
        data[row_name] = values
    return data


def main(output_path: str):
    table_dict = parse_table(SCENARIO_TABLE)
    # Target date
    target_date = '4/14'
    # Get values
    netapp_value = table_dict['netapp inc .'][target_date]
    it_index_value = table_dict['s&p 500 information technology'][target_date]
    # Difference (NetApp - IT index)
    diff = netapp_value - it_index_value
    # Format with two decimals and percentage sign. Assumes values are already percentages based on $100 base.
    answer = f"{diff:.2f}%"

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()
    main(args.output)