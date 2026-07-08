import argparse
import re

SCENARIO_TABLE = """
|cash|$ 6406|
|-|-|
|accounts receivable|2139|
|amortizable intangibles|8330|
|goodwill|29405|
|deferred tax assets net|3410|
|other assets including investment in tradehelm|1429|
|accounts payable accrued expenses and deferred revenue|-8701 ( 8701 )|
|total purchase price|$ 42418|
"""

def parse_value(raw: str) -> float:
    """Convert a raw table cell containing a number into a float.
    It removes common finance notations such as dollar signs, commas, and parentheses.
    """
    # remove dollar sign and commas
    cleaned = raw.replace('$', '').replace(',', '').strip()

    # handle parenthesis for negative numbers e.g. "( 8701 )"
    negative = False
    if '(' in cleaned and ')' in cleaned:
        negative = True
        cleaned = cleaned.replace('(', '').replace(')', '').strip()

    # pick the first numeric token we see (before any spaces)
    match = re.search(r"[-]?\d+\.?\d*", cleaned)
    if not match:
        raise ValueError(f"Cannot parse numeric value from {raw!r}")
    value = float(match.group())
    return -value if negative else value


def extract_financials(table_str: str):
    """Extract a dict of {key: numeric_value} from the markdown-like table string."""
    financials = {}
    for line in table_str.splitlines():
        line = line.strip()
        if not line.startswith('|') or line == '|-|-|':
            continue
        # remove the leading and trailing '|'
        parts = line.strip('|').split('|')
        if len(parts) < 2:
            continue
        key = parts[0].strip().lower()
        value_raw = parts[1].strip()
        financials[key] = parse_value(value_raw)
    return financials

def compute_goodwill_percentage(financials: dict) -> float:
    goodwill = financials.get('goodwill')
    total = financials.get('total purchase price')
    if goodwill is None or total is None or total == 0:
        raise ValueError("Required keys are missing or total is zero")
    return round(goodwill / total * 100, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of goodwill in purchase price")
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    financials = extract_financials(SCENARIO_TABLE)
    percentage = compute_goodwill_percentage(financials)
    answer = f"{percentage}%"

    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(answer)

if __name__ == "__main__":
    main()