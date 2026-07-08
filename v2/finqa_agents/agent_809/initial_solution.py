import argparse, re, json, sys, os

def parse_table(table_str):
    data = {}
    for line in table_str.splitlines():
        line = line.strip()
        if not line.startswith('|') or line.startswith('|-'):
            continue  # skip header/sep or empty
        # remove surrounding '|'
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) < 2:
            continue
        key, val = parts[0].lower(), parts[1]
        # extract first integer (could be negative)
        match = re.search(r'-?\d[\d,]*', val.replace('$', ''))
        if match:
            num = int(match.group(0).replace(',', ''))
            data[key] = num
    return data

def compute_goodwill_percentage(table_dict):
    try:
        goodwill = table_dict['goodwill']
        total_alloc = table_dict['total purchase allocation']
    except KeyError as e:
        raise ValueError(f"Missing expected key in table: {e}")
    ratio = goodwill / total_alloc
    perc = round(ratio * 100)
    return f"{perc}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The relevant table extracted from the scenario description
    table_str = """
    |cash paid|$ 373519|
    |fair value of shares to be acquired through a follow-on merger|34054|
    |fair value of equity awards allocated to purchase consideration|9383|
    |total purchase consideration|$ 416956|
    |goodwill|247482|
    |identifiable intangibles assets acquired|108867|
    |cash and other assets acquired|137222|
    |liabilities assumed|-76615 ( 76615 )|
    |total purchase allocation|$ 416956|
    """

    table_dict = parse_table(table_str)
    answer = compute_goodwill_percentage(table_dict)

    # write answer to output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
