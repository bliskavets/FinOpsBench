import argparse
import re

TABLE_TEXT = """
|balance january 1 2007|$ 70|
|-|-|
|additions based on tax positions related to the current year|12|
|additions for tax positions of prior years|3|
|reductions for tax positions related to the current year|-23 ( 23 )|
|settlements|-6 ( 6 )|
|expiration of statute of limitations|-3 ( 3 )|
|balance december 31 2007|$ 53|
"""

def extract_value(label):
    pattern = rf"\|{label}\|([^|]+)\|"
    match = re.search(pattern, TABLE_TEXT, re.IGNORECASE)
    if not match:
        raise ValueError(f"Label '{label}' not found in table.")
    raw = match.group(1).strip()
    # remove $ and parentheses and whitespace
    raw = raw.replace('$', '').strip()
    # Some entries like "-23 ( 23 )" include explanatory parentheses – keep the first token
    first_token = raw.split()[0]
    # Remove commas if any
    first_token = first_token.replace(',', '')
    return float(first_token)

def compute_change():
    beg = extract_value('balance january 1 2007')
    end = extract_value('balance december 31 2007')
    return end - beg

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=str, required=True)
    args = parser.parse_args()

    change = compute_change()
    # expected answer is -17 (in millions)
    with open(args.output, 'w') as f:
        # Ensure we output as int without decimal .0
        if change.is_integer():
            f.write(str(int(change)))
        else:
            f.write(str(change))

if __name__ == '__main__':
    main()