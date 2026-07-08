import argparse, re, sys

def parse_price(value_str):
    """Convert a price string like '$ 54.12' or '54.12' to float"""
    value_str = value_str.strip()
    # remove dollar sign and any commas
    value_str = value_str.replace('$', '').replace(',', '')
    try:
        return float(value_str)
    except ValueError:
        # sometimes value may be like '$ 54.12/bbl' etc. remove non-digit trailing
        match = re.match(r"([0-9]*\.?[0-9]+)", value_str)
        if match:
            return float(match.group(1))
        raise

def extract_prices(table_text, keyword):
    """Given the markdown table text and the row keyword, return list of numeric entries for 2018,2017,2016"""
    for line in table_text.splitlines():
        if keyword.lower() in line.lower():
            # split by '|', ignore first and last empty due to leading/ending pipe
            cells = [c.strip() for c in line.strip().split('|') if c.strip() != '']
            # first cell is the description, next three are 2018,2017,2016
            if len(cells) >= 4:
                return [parse_price(c) for c in cells[1:4]]
    raise ValueError(f"Row with keyword '{keyword}' not found")

def main():
    scenario = """
||2018|2017|2016|
|-|-|-|-|
|brent oil prices ( $ /bbl ) ( 1 )|$ 71.34|$ 54.12|$ 43.64|
|wti oil prices ( $ /bbl ) ( 2 )|65.23|50.80|43.29|
|natural gas prices ( $ /mmbtu ) ( 3 )|3.15|2.99|2.52|
"""
    # extract table text only from scenario (in this snippet scenario is only table)
    table_text = scenario

    wti_prices = extract_prices(table_text, 'wti oil prices')
    natgas_prices = extract_prices(table_text, 'natural gas prices')

    # Index mapping: [2018, 2017, 2016]
    wti_2017 = wti_prices[1]
    natgas_2017 = natgas_prices[1]

    percentage = (natgas_2017 / wti_2017) * 100
    # round to two decimal places as in answer
    answer = f"{percentage:.2f}%"
    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where answer will be written")
    args = parser.parse_args()

    ans = main()
    with open(args.output, 'w') as f:
        f.write(ans)
