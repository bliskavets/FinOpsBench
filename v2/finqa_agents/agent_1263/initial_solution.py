import argparse
import re

def extract_amount(text, label):
    """Find the number (possibly with $ sign and commas) after the given label in text."""
    # use regex to find the row that starts with the label (case-insensitive, allow extra spaces)
    pattern = rf"{re.escape(label)}\s*\|\s*\$?\s*([-\d.,() ]+)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find amount for label '{label}'.")
    raw = match.group(1).strip()
    # clean number string: remove $ , spaces, parentheses
    negative = False
    if raw.startswith('(') and raw.endswith(')'):
        negative = True
        raw = raw[1:-1]
    raw = raw.replace(',', '').replace(' ', '')
    value = float(raw)
    if negative:
        value = -value
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Embedded table text (markdown style as provided)
    table_text = """|( amounts in millions )|amount|
|-|-|
|unrecognized tax benefits as of december 31 2006|$ 21.3|
|gross increases 2013 tax positions in prior periods|0.5|
|gross decreases 2013 tax positions in prior periods|-0.4 ( 0.4 )|
|gross increases 2013 tax positions in the current period|0.5|
|settlements with taxing authorities|-3.0 ( 3.0 )|
|lapsing of statutes of limitations|-0.2 ( 0.2 )|
|unrecognized tax benefits as of december 29 2007|$ 18.7|"""

    amount_2006 = extract_amount(table_text, 'unrecognized tax benefits as of december 31 2006')
    amount_2007 = extract_amount(table_text, 'unrecognized tax benefits as of december 29 2007')

    net_change = amount_2007 - amount_2006  # in millions

    answer = str(round(net_change, 1)).rstrip('0').rstrip('.') if net_change % 1 == 0 else str(net_change)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()